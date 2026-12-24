"""CPU adapter for the specific LeRobot checkpoints used in Table 11."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from safetensors import safe_open
from safetensors.torch import save_file


@dataclass(frozen=True)
class Profile:
    repo: str
    revision: str
    chunk: int
    execute: int
    cameras: tuple[str, ...]

    @property
    def xvla(self):
        return self.repo == "lerobot/xvla-libero"

    @property
    def layer(self):
        if self.xvla:
            return "model.vlm.multi_modal_projector.image_projection"
        return "model.vlm_with_expert.vlm.model.connector.modality_projection.proj"


PROFILES = {
    "smol-rotation": Profile(
        "lerobot/smolvla_libero",
        "1611e7bf8e0769ca05e39c7604fdee32a96dd82d",
        50,
        10,
        ("camera1", "camera2"),
    ),
    "smol-libero90": Profile(
        "asdl-unist/smolvla_base-phase_libero-90_vlm_excluded",
        "3d26897f47c06b671b9c4060665b1fa2c9f02639",
        10,
        5,
        ("image", "wrist_image"),
    ),
    "xvla-libero90": Profile(
        "lerobot/xvla-libero",
        "8e6aeef01f634f5d3b5be4340328f19cc2c25a65",
        30,
        30,
        ("image", "image2"),
    ),
    "smol-metaworld": Profile(
        "lerobot/smolvla_metaworld",
        "8d82bdf3487776404e5e863f585c9d5210b96d14",
        50,
        50,
        ("camera1",),
    ),
}


def _digest(tensor):
    raw = tensor.detach().contiguous().view(torch.uint8).cpu().numpy()
    return hashlib.sha256(raw).hexdigest()


def save_update(path, profile, weight, delta):
    if weight.shape != delta.shape or not torch.isfinite(delta).all():
        raise ValueError("Invalid update")
    metadata = {
        "profile": profile,
        "projection": PROFILES[profile].layer,
        "base": _digest(weight),
    }
    save_file(
        {"delta": delta.detach().contiguous().cpu()}, str(path), metadata=metadata
    )


@torch.no_grad()
def apply_update(path, profile, weight):
    """Apply a saved delta once. The original projection must match the fit."""
    with safe_open(str(path), framework="pt", device="cpu") as f:
        info = f.metadata() or {}
        if (
            info.get("profile") != profile
            or info.get("projection") != PROFILES[profile].layer
            or info.get("base") != _digest(weight)
        ):
            raise ValueError(
                "Update does not match the original projection. Reload the base checkpoint."
            )
        delta = f.get_tensor("delta")
    if weight.shape != delta.shape:
        raise ValueError("Update has the wrong shape")
    result = (weight.float() + delta.float()).to(weight.dtype)
    if not torch.isfinite(result).all():
        raise ValueError("Nonfinite updated projection")
    weight.copy_(result)


class Policy:
    """Single-checkpoint adapter. Import LeRobot only when loading the model."""

    def __init__(self, profile, checkpoint=None, tokenizer=None):
        import lerobot.envs.factory  # noqa: F401 - registers LeRobot environments
        from lerobot.configs import PreTrainedConfig
        from lerobot.policies import make_pre_post_processors

        self.name = profile
        self.spec = spec = PROFILES[profile]
        if checkpoint is None:
            from huggingface_hub import snapshot_download

            checkpoint = snapshot_download(
                spec.repo,
                revision=spec.revision,
                allow_patterns=["*.json", "*.safetensors"],
            )
        root = str(Path(checkpoint).resolve())
        cfg = PreTrainedConfig.from_pretrained(root)
        cfg.pretrained_path = root
        cfg.device = "cpu"
        if (cfg.chunk_size, cfg.n_action_steps) != (spec.chunk, spec.execute):
            raise ValueError("Unexpected action horizon for this profile")
        if spec.xvla:
            from lerobot.policies.xvla.modeling_xvla import XVLAPolicy
            from lerobot.policies.xvla.processor_xvla import (
                make_xvla_libero_pre_post_processors,
            )

            self.envpre, self.envpost = make_xvla_libero_pre_post_processors()
            cls = XVLAPolicy
        else:
            from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy

            cls = SmolVLAPolicy
        self.model = cls.from_pretrained(root, config=cfg).eval().cpu()
        overrides = {"device_processor": {"device": "cpu"}}
        if tokenizer:
            overrides["tokenizer_processor"] = {"tokenizer_name": str(tokenizer)}
        self.pre, self.post = make_pre_post_processors(
            policy_cfg=cfg, pretrained_path=root, preprocessor_overrides=overrides
        )
        self.layer = self.model.get_submodule(spec.layer)
        expected = (1024, 2048) if spec.xvla else (960, 12288)
        if self.layer.weight.shape != expected:
            raise ValueError(f"Expected projection {expected}")
        self.weight = self.layer.weight
        self.noise_shape = (
            1,
            spec.chunk,
            self.model.model.dim_action if spec.xvla else 32,
        )

    def _obs(self, scene, state, task, wrist):
        from lerobot.envs.utils import prepare_canonical_observation

        if (len(self.spec.cameras) == 2) != (wrist is not None):
            raise ValueError(f"{self.name} expects {len(self.spec.cameras)} camera(s)")
        batch = {"observation.state": np.asarray(state, dtype=np.float32)}
        for key, frames in zip(self.spec.cameras, (scene, wrist)):
            if (
                frames.dtype != np.uint8
                or frames.ndim != 4
                or frames.shape[-1] != 3
                or len(frames) != len(state)
            ):
                raise ValueError("Expected aligned uint8 RGB batches")
            batch["observation.images." + key] = frames
        obs = prepare_canonical_observation(batch)
        obs["task"] = [task] * len(state)
        return self.pre(self.envpre(obs) if self.spec.xvla else obs)

    @torch.inference_mode()
    def features(self, scene, state, task, wrist=None):
        """Capture projection inputs in bfloat16, one tensor per camera."""
        obs = self._obs(scene, state, task, wrist)
        buf = []

        def record(module, args):
            buf.append(args[0].detach().bfloat16())

        handle = self.layer.register_forward_pre_hook(record)
        try:
            if self.spec.xvla:
                ims, valid = self.model._prepare_images(obs)
                if not valid[:, :2].all() or valid.sum() != 2 * len(scene):
                    raise ValueError("Unexpected X-VLA camera mask")
                self.model.model.vlm.get_image_features(ims[valid.bool()])
                if len(buf) != 1:
                    raise RuntimeError("Expected one batched projection")
                return tuple(buf[0].reshape(len(scene), 2, *buf[0].shape[1:]).unbind(1))
            imgs, masks = self.model.prepare_images(obs)
            for j in range(len(self.spec.cameras)):
                if not masks[j].all():
                    raise ValueError("Missing SmolVLA camera input")
                self.model.model.vlm_with_expert.embed_image(imgs[j])
            if len(buf) != len(self.spec.cameras):
                raise RuntimeError("Unexpected projection call count")
            return tuple(buf)
        finally:
            handle.remove()

    @torch.inference_mode()
    def actions(self, scene, state, task, wrist, generator):
        obs = self._obs(
            scene[None], state[None], task, None if wrist is None else wrist[None]
        )
        noise = torch.randn(self.noise_shape, generator=generator)
        out = self.post(self.model.predict_action_chunk(obs, noise=noise))[0]
        if self.spec.xvla:
            out = self.envpost({"action": out})["action"]
        if not torch.isfinite(out).all():
            raise RuntimeError("Nonfinite policy actions")
        return out[: self.spec.execute].float().cpu().numpy()
