"""Fit a single projection update or an image-only control from calibration NPZ files."""

import argparse
from pathlib import Path

import numpy as np
import torch

from wsp4vla import Calibration, References, fit
from wsp4vla.policy import PROFILES, Policy, save_update
from wsp4vla.vision import CONDITIONS, fit_image_control, perturb


def load(path):
    with np.load(path, allow_pickle=False) as archive:
        row = dict(archive)
    if not {"scene", "state", "task"} <= row.keys() or not len(row["scene"]):
        raise ValueError(f"{path} needs scene, state and task")
    if any(
        len(row[k]) != len(row["scene"])
        for k in ("state", "wrist", "changed")
        if k in row
    ):
        raise ValueError(f"Frame counts do not match in {path}")
    return row


def features(policy, row, images):
    wrist = row.get("wrist")
    parts = []
    for offset in range(0, len(images), 8):
        ix = slice(offset, offset + 8)
        parts.append(
            policy.features(
                images[ix],
                row["state"][ix],
                str(row["task"].item()),
                None if wrist is None else wrist[ix],
            )
        )
    return tuple(torch.cat(xs) for xs in zip(*parts, strict=True))


def group(policy, row, changes, shuffle=None):
    clean, *hand = features(policy, row, row["scene"])
    if changes == ["rotation"]:
        if "changed" not in row or row["changed"].shape != row["scene"].shape:
            raise ValueError(
                "Rotation needs simulator pairs stored as scene and changed"
            )
        changed = [features(policy, row, row["changed"])[0]]
        if shuffle:
            rng = np.random.default_rng(
                [20261220, int(row["index"]), int(row["view"]), shuffle]
            )
            clean = clean[rng.permutation(len(clean))]
    else:
        changed = []
        for condition in changes:
            frames = np.stack([perturb(x, condition) for x in row["scene"]])
            changed.append(features(policy, row, frames)[0])
    return Calibration(clean, changed, *hand)


def extra(policy, paths):
    if not paths:
        return None
    parts = []
    for path in paths:
        row = load(path)
        parts.append(features(policy, row, row["scene"]))
    return References(*(torch.cat(xs) for xs in zip(*parts, strict=True)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("--calibration", required=True, type=Path, nargs="+")
    parser.add_argument("--reference", type=Path, nargs="+", default=[])
    parser.add_argument(
        "--changes", nargs="+", required=True, choices=(*CONDITIONS, "rotation")
    )
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--tokenizer", type=Path)
    control = parser.add_mutually_exclusive_group()
    control.add_argument(
        "--target",
        choices=["matched", "mean_reference", "mean_residual"],
        default="matched",
    )
    control.add_argument(
        "--shuffle",
        type=int,
        choices=[1, 2],
        help="Permute within a rotation task and angle",
    )
    control.add_argument(
        "--modified",
        action="store_true",
        help="Use the modified penalties from Table 2",
    )
    control.add_argument(
        "--unprotected", action="store_true", help="Remove the clean-input penalty"
    )
    control.add_argument(
        "--image-control",
        action="store_true",
        help="Fit an image correction without loading a model",
    )
    args = parser.parse_args()
    rotation = args.changes == ["rotation"]
    paths = [p.resolve() for p in args.calibration + args.reference]
    if len(set(paths)) != len(paths) or len(set(args.changes)) != len(args.changes):
        parser.error("Pass each frame file and each change only once")
    if ("rotation" in args.changes and not rotation) or (
        args.profile == "smol-rotation"
    ) != rotation:
        parser.error("Use rotation alone with the smol-rotation profile")
    if not rotation and (args.modified or args.shuffle):
        parser.error("The modified penalties and shuffle controls use rotation")
    if args.image_control and (rotation or len(args.changes) != 1 or args.reference):
        parser.error(
            "The image control uses one fixed-camera change and no reference set"
        )
    if args.profile == "smol-metaworld" and (
        args.reference or not set(args.changes) <= {"shadow", "occlusion"}
    ):
        parser.error(
            "Meta-World uses shadow and/or occlusion, without extra references"
        )
    suffix = ".npz" if args.image_control else ".safetensors"
    if args.out.exists() or args.out.suffix != suffix:
        parser.error(f"Choose a new {suffix} output file")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.image_control:
        frames = np.concatenate([load(p)["scene"] for p in args.calibration])
        np.savez(args.out, **fit_image_control(frames, args.changes[0]))
        return
    torch.set_flush_denormal(True)
    torch.set_num_threads(2)
    policy = Policy(args.profile, args.checkpoint, args.tokenizer)
    references = extra(policy, args.reference)
    groups = [
        group(policy, load(path), args.changes, args.shuffle)
        for path in args.calibration
    ]
    delta = fit(
        policy.weight,
        groups,
        references=references,
        target=args.target,
        protection=0 if args.unprotected else (1 if args.modified else 2),
        ridge="trace" if args.modified else "median",
    )
    # The camera study stores a half-precision update before adding it to W.
    save_update(
        args.out, args.profile, policy.weight, delta.half() if rotation else delta
    )
    print(
        f"Saved {args.out} from {len(groups)} groups, {sum(len(t.clean) * len(t.changed) for t in groups)} image pairs"
    )


if __name__ == "__main__":
    main()
