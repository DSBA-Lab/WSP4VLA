"""Single-environment CPU adapters for the paper's two simulation benchmarks."""

import gc
import json
import re
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

import numpy as np

TASKS = json.loads(Path(__file__).with_name("tasks.json").read_text())
ANGLES = (20, -20, 35, -35)
SUFFIX = re.compile(
    r"\s+(view \d.*|add \d+|light \d+|table \d+|tb \d+|level\d*.*|initstate .*|moved.*)$"
)


@dataclass
class Frame:
    scene: np.ndarray
    state: np.ndarray
    wrist: np.ndarray | None = None


def _frame(obs):
    return Frame(
        *(
            np.asarray(obs[k]).copy()
            for k in (
                "observation.images.camera1",
                "observation.state",
                "observation.images.camera2",
            )
        )
    )


@contextmanager
def _view(task, angle):
    # LIBERO-Plus reads the view from a suffix on the original BDDL path.
    from libero.libero.envs.env_wrapper import ControlEnv

    original = ControlEnv.__init__
    requested = []

    def with_view(self, bddl_file_name, *args, **kwargs):
        path = Path(bddl_file_name)
        base = path.stem.partition("_view_")[0]
        if base != task["task"]:
            raise ValueError(
                f"Unexpected benchmark revision. Found {base} instead of {task['task']}"
            )
        requested.append(base)
        target = path.with_name(f"{base}_view_{angle % 360}_0_100_0_0_initstate_0.bddl")
        return original(self, str(target), *args, **kwargs)

    with patch.object(ControlEnv, "__init__", with_view):
        yield
    if not requested:
        raise RuntimeError("LIBERO-Plus did not construct the requested view")


class Libero:
    def __init__(self, task, angle, absolute):
        import lerobot.envs.factory  # noqa: F401 - initialize the environment registry first
        from lerobot.envs.configs import LiberoPlusEnvConfig
        from lerobot.envs.factory import make_env

        suite, idx = task["suite"], task["id"]
        self.absolute = absolute
        cfg = LiberoPlusEnvConfig(
            task=suite,
            task_ids=[idx],
            observation_height=256,
            observation_width=256,
            camera_name_mapping={
                "agentview_image": "camera1",
                "robot0_eye_in_hand_image": "camera2",
            },
        )
        with _view(task, angle) if angle is not None else nullcontext():
            self.vector = make_env(cfg, n_envs=1, use_async_envs=False)[suite][idx]
            self.vector.reset(seed=[0])
        self.inner = self.vector._envs[0]
        self.instruction = SUFFIX.sub("", self.inner.task_description)
        self.limit = int(self.inner._max_episode_steps)

    def reset(self, start):
        if not 0 <= start < len(self.inner._init_states):
            raise ValueError(f"Invalid start index {start}")
        if self.absolute:
            for robot in self.inner._env.robots:
                robot.controller.use_delta = True
            self.inner.control_mode = "absolute"
        self.inner.init_state_id = start
        obs, _ = self.vector.reset(seed=[0])
        if self.absolute and self.inner._env.robots[0].controller.use_delta:
            raise RuntimeError("X-VLA requires absolute control")
        self.frame = _frame({k: v[0] for k, v in obs.items()})

    def observe(self):
        return self.frame

    def step(self, action):
        raw, _, _, _, info = self.inner.step(
            action if self.absolute else np.clip(action, -1, 1)
        )
        self.frame = _frame(self.vector._canonical_observation(raw))
        ok = bool(info["is_success"])
        return ok, ok

    def close(self):
        self.vector.close()


class MetaWorld:
    limit = 400

    def __init__(self, task):
        import lerobot.envs.factory  # noqa: F401
        from lerobot.sim.integrations.metaworld import MetaworldEnv

        self.env = MetaworldEnv(task=task["task"], obs_type="pixels_agent_pos")

    def reset(self, start):
        self.env.reset(seed=start)
        self.instruction = self.env.task_description
        self.inner = self.env._env
        self.raw = self.inner._get_obs()

    def observe(self):
        return Frame(self.env.render().copy(), self.raw[:4].astype(np.float32))

    def step(self, action):
        self.raw, _, done, truncated, info = self.inner.step(np.clip(action, -1, 1))
        ok = bool(info["success"])
        return ok, bool(ok or done or truncated)

    def close(self):
        self.env.close()
        self.inner = None
        self.env = None
        # Release OSMesa renderers while the OpenGL bindings are still loaded.
        gc.collect()


@contextmanager
def environment(task, angle=0, absolute=False):
    if task["suite"] == "metaworld":
        if angle or absolute:
            raise ValueError("Meta-World uses a fixed camera and relative actions")
        env = MetaWorld(task)
    else:
        env = Libero(task, angle, absolute)
    try:
        yield env
    finally:
        env.close()
