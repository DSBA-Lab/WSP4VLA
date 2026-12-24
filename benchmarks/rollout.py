"""Collect calibration frames or evaluate one policy on a published split."""

import argparse
import csv
from contextlib import nullcontext
from pathlib import Path

import numpy as np
import torch

from wsp4vla.policy import PROFILES, Policy, apply_update
from wsp4vla.vision import CONDITIONS, correct_image, perturb

from .environments import ANGLES, TASKS, environment


def starts(group, task, collect, fresh):
    """Rotation crosses seeds with starts. Other panels pair them in order."""
    if collect:
        if group == "libero90_source":
            seed = 9319
        elif group in ("rotation", "development", "references"):
            seed = 0
        else:
            seed = 59011
        return [(s, seed) for s in task["calibration"]]
    if fresh:
        return list(zip(task["fresh"], [313, 419, 557], strict=True))
    if group == "rotation":
        return [(s, k) for s in task["test"] for k in (17, 29)]
    seeds = (
        [75101, 75113]
        if group.endswith("_test")
        else [64101, 64109, 64123][: len(task["test"])]
    )
    return list(zip(task["test"], seeds, strict=True))


def trajectory(
    policy, env, start, seed, condition="clean", control=None, collect=False
):
    env.reset(start)
    g = torch.Generator().manual_seed(seed)
    meta = policy.name == "smol-metaworld"
    limit = 57 if collect and meta else env.limit
    frames, actions = {}, []
    step = 0
    while step < limit:
        frame = env.observe()
        if collect and not meta:
            frames[step] = frame
        scene = perturb(frame.scene, condition)
        if control is not None:
            scene = correct_image(scene, control)
        chunk = policy.actions(scene, frame.state, env.instruction, frame.wrist, g)
        for action in chunk:
            if collect:
                if meta and step % 8 == 0:
                    frames[step] = env.observe()
                actions.append(action.copy())
            success, done = env.step(action)
            step += 1
            if done or step == limit:
                return success, step, frames, actions


def sample(group, frames, actions, twin, start):
    steps = list(frames)
    if group in ("development", "references"):
        steps = steps[::2]
    else:
        ids = np.linspace(0, len(steps) - 1, min(8, len(steps))).round().astype(int)
        steps = [steps[i] for i in ids]
    saved = [frames[t] for t in steps]
    sample = {
        "scene": np.stack([f.scene for f in saved]),
        "state": np.stack([f.state for f in saved]),
    }
    if saved[0].wrist is not None:
        sample["wrist"] = np.stack([f.wrist for f in saved])
    if twin is not None:
        # Replay the original actions, never predictions from a second trajectory.
        twin.reset(start)
        matched = []
        for i in range(steps[-1] + 1):
            if i in steps:
                changed, clean = frames[i], twin.observe()
                if not (
                    np.array_equal(changed.state, clean.state)
                    and np.array_equal(changed.wrist, clean.wrist)
                ):
                    raise RuntimeError(f"Unmatched calibration state at step {i}")
                matched.append(clean.scene)
            if i < steps[-1]:
                twin.step(actions[i])
        sample["changed"] = sample["scene"]
        sample["scene"] = np.stack(matched)
    return sample


def collect_task(policy, group, index, folder):
    task = TASKS[group][index]
    angles = (
        ANGLES
        if group == "rotation"
        else [None if group in ("references", "development") else 0]
    )
    for view, angle in enumerate(angles):
        if group == "rotation":
            twin = environment(task, 0)
        elif group == "development":
            twin = environment(dict(task, id=task["twin"]), None)
        else:
            twin = nullcontext()
        name = f"{index:03d}-{view}.npz"
        with twin as clean, environment(task, angle) as env:
            parts = []
            for start, seed in starts(group, task, True, False):
                _, _, frames, actions = trajectory(
                    policy, env, start, seed, collect=True
                )
                parts.append(sample(group, frames, actions, clean, start))
            record = {k: np.concatenate([d[k] for d in parts]) for k in parts[0]}
            with (folder / name).open("xb") as f:
                np.savez_compressed(
                    f,
                    **record,
                    task=env.instruction,
                    index=index,
                    view=view,
                    group=group,
                )
            print(
                f"{name}  {len(record['scene'])} frames  {env.instruction}", flush=True
            )


def evaluate_task(policy, group, index, args, writer, control):
    task = TASKS[group][index]
    angles = (*ANGLES, 0) if group == "rotation" else (0,)
    for angle in angles:
        with environment(task, angle, policy.spec.xvla) as env:
            for start, seed in starts(group, task, False, args.fresh):
                for condition in args.inputs:
                    ok, steps, _, _ = trajectory(
                        policy, env, start, seed, condition, control
                    )
                    writer.writerow(
                        [
                            args.profile,
                            group,
                            index,
                            start,
                            seed,
                            angle,
                            condition,
                            int(ok),
                            steps,
                        ]
                    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["collect", "evaluate"])
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("group", choices=TASKS)
    parser.add_argument(
        "--tasks", type=int, nargs="+", help="Zero-based task indices. Defaults to all."
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Directory for collection, new CSV file for evaluation",
    )
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--tokenizer", type=Path)
    parser.add_argument(
        "--inputs", choices=("clean", *CONDITIONS), nargs="+", default=["clean"]
    )
    parser.add_argument(
        "--fresh", action="store_true", help="Use the rotation pairing-control starts"
    )
    exclusive = parser.add_mutually_exclusive_group()
    exclusive.add_argument("--update", type=Path)
    exclusive.add_argument("--image-control", type=Path)
    args = parser.parse_args()
    group = args.group
    collect = args.mode == "collect"
    tasks = TASKS[group]
    indices = range(len(tasks)) if args.tasks is None else args.tasks
    if not set(indices) <= set(range(len(tasks))) or len(indices) != len(set(indices)):
        parser.error("Invalid or repeated task index")
    if ("calibration" if collect else "test") not in tasks[0]:
        parser.error("This split does not support the selected mode")
    if group.startswith("metaworld"):
        profiles = ["smol-metaworld"]
    elif group.startswith("libero90") and (not collect or group != "libero90_source"):
        profiles = ["smol-libero90"] if collect else ["smol-libero90", "xvla-libero90"]
    else:
        profiles = ["smol-rotation"]
    if args.profile not in profiles:
        parser.error(f"Choose one of {profiles} for this panel")
    if collect and (
        args.inputs != ["clean"] or args.update or args.image_control or args.fresh
    ):
        parser.error(
            "Collect frames with the original policy and default camera settings"
        )
    if (
        args.fresh
        and group != "rotation"
        or group == "rotation"
        and args.inputs != ["clean"]
    ):
        parser.error(
            "The rotation panel uses simulator views. Only that panel has fresh starts."
        )
    if (
        len(args.inputs) != len(set(args.inputs))
        or args.profile == "smol-metaworld"
        and "translation" in args.inputs
    ):
        parser.error("Invalid or duplicate evaluation conditions")
    if not collect and args.out.exists():
        parser.error("Choose a new output file")
    torch.set_flush_denormal(True)
    torch.set_num_threads(1)
    policy = Policy(args.profile, args.checkpoint, args.tokenizer)
    if collect:
        args.out.mkdir(parents=True, exist_ok=True)
        for index in indices:
            collect_task(policy, group, index, args.out)
        return
    control = None
    if args.update:
        apply_update(args.update, args.profile, policy.weight)
    if args.image_control:
        with np.load(args.image_control, allow_pickle=False) as archive:
            control = dict(archive)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "model",
                "group",
                "task",
                "start",
                "seed",
                "degrees",
                "input",
                "success",
                "steps",
            ]
        )
        for index in indices:
            evaluate_task(policy, group, index, args, writer, control)
            f.flush()
            print(f"Recorded task {index}", flush=True)


if __name__ == "__main__":
    main()
