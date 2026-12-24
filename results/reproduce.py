"""Recover the paper's success counts and paired bootstrap intervals from the released outcomes."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
TASKS = json.loads((ROOT.parent / "benchmarks/tasks.json").read_text())
N = 20_000
MODELS = ("xvla-libero90", "smol-libero90", "smol-metaworld")


def read(panel, n, methods, keys):
    with (ROOT / f"{panel}.csv").open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != n or len({tuple(r[k] for k in keys) for r in rows}) != n:
        raise ValueError(f"Missing or duplicate {panel} trials")
    for r in rows:
        for k in ("task", "start", "seed", *methods):
            r[k] = int(r[k])
        if any(r[k] not in (0, 1) for k in methods):
            raise ValueError("Expected binary successes")
    return rows


def table(head, rows):
    def line(row):
        return "| " + " | ".join(map(str, row)) + " |"

    return "\n".join([line(head), line(["---"] * len(head)), *map(line, rows)])


def interval(d, boot):
    low, high = np.percentile(boot, [2.5, 97.5]) * 100
    return f"{100 * d.mean():+.1f} [{low:.1f}, {high:.1f}]"


def by_task(diff, seed=64666):
    # Trial order is task-major. Keep all starts and conditions for a task together.
    d = diff.reshape(len(diff), -1).mean(1)
    sample = np.random.default_rng(seed).choice(d, (N, len(d)))
    return interval(d, sample.mean(1))


def count(x):
    return f"{x.sum()}/{x.size}"


def rotation(fresh):
    panel = "pairing" if fresh else "rotation"
    methods = [
        "original",
        *(
            ["shuffle1", "shuffle2", "mean_reference"]
            if fresh
            else ["source", "angle_matched"]
        ),
        "matched",
    ]
    if not fresh:
        methods.append("modified")
    rows = read(
        panel, 180 if fresh else 1200, methods, ["task", "start", "seed", "degrees"]
    )
    tasks = TASKS["rotation"]
    state = "fresh" if fresh else "test"
    values = {(r["task"], r["start"], r["seed"], int(r["degrees"])): r for r in rows}
    data = {}
    result = []
    for m in methods:
        a = np.array(
            [
                [
                    [
                        values[j, s, seed, angle][m]
                        for angle in (20, -20, 35, -35, 0)
                        for seed in ([[313, 419, 557][i]] if fresh else [17, 29])
                    ]
                    for i, s in enumerate(t[state])
                ]
                for j, t in enumerate(tasks)
            ]
        )
        clean = a[..., (-1 if fresh else -2) :]
        x = data[m] = a[..., : -clean.shape[-1]]
        base = data["original"]
        result.append(
            [
                m,
                count(x),
                count(clean),
                (x * base).sum(),
                (base * (1 - x)).sum(),
                (x * (1 - base)).sum(),
            ]
        )
    comparisons = [
        ("matched", "original"),
        ("matched", "source"),
        ("matched", "modified"),
    ]
    if fresh:
        data["shuffled"] = (data["shuffle1"] + data["shuffle2"]) / 2
        comparisons = [
            ("matched", "shuffled"),
            ("matched", "mean_reference"),
            ("mean_reference", "shuffled"),
        ]
    ci = []
    for left, right in comparisons:
        d = (data[left] - data[right]).mean(2)
        if fresh:
            rng = np.random.default_rng(20261221)
            ids = rng.integers(12, size=(N, 12, 1))
            starts = rng.integers(3, size=(N, 12, 3))
            boot = d[ids, starts].mean((1, 2))
        else:
            rng = np.random.default_rng(20261217)
            boot = np.zeros(N)
            for suite in sorted({t["suite"] for t in tasks}):
                ids = rng.choice(
                    [j for j, t in enumerate(tasks) if t["suite"] == suite], (N, 3, 1)
                )
                starts = rng.integers(10, size=(N, 3, 10))
                boot += d[ids, starts].mean((1, 2)) / 4
        ci.append([left, right, interval(d, boot)])
    return [
        table(
            ["Method", "Rotated", "Clean", "Kept on rotation", "Lost", "Gained"], result
        ),
        table(["Method", "Baseline", "Rotated Δ (pp) [95% CI]"], ci),
    ]


def _joint_reader(values, tasks, seeds):
    """Index the long-form outcomes once and return [task, start, change] arrays."""

    def get(method, conditions, clean=False):
        return np.array(
            [
                [
                    [
                        values[j, s, seed, method, z, "clean" if clean else z]
                        for z in conditions
                    ]
                    for s, seed in zip(t["test"], seeds, strict=True)
                ]
                for j, t in enumerate(tasks)
            ]
        )

    return get


def joint():
    rows = read(
        "joint",
        2560,
        ["success"],
        ["model", "task", "start", "seed", "method", "condition", "input"],
    )
    deployment, source, overlap, controls, shared = [], [], [], [], []
    for model in (MODELS[0], MODELS[-1]):
        libero = model == MODELS[0]
        tasks = TASKS["libero90_joint" if libero else "metaworld_joint"]
        seeds = [64101, 64109] if libero else [64101, 64109, 64123]
        all_changes = (["blur"] if libero else []) + ["shadow", "occlusion"]
        local = ["blur"] if libero else all_changes
        values = {
            (
                r["task"],
                r["start"],
                r["seed"],
                r["method"],
                r["condition"],
                r["input"],
            ): r["success"]
            for r in rows
            if r["model"] == model
        }

        get = _joint_reader(values, tasks, seeds)
        base = get("original", local)
        clean = get("original", ["clean"])
        specific = get("per_task", local)
        for method in ("original", "per_task", "joint"):
            a = get(method, local)
            c = (
                get(method, local, True)
                if method == "per_task"
                else get(method, ["clean"])
            )
            gains = a * (1 - base)
            deployment.append(
                [
                    model,
                    method,
                    count(a),
                    gains.sum(),
                    (gains * clean).sum(),
                    ((1 - a) * base).sum(),
                    count(c),
                    by_task(a - specific) if method == "joint" else "—",
                ]
            )
        failed = clean * (1 - base)
        x, y = get("shared", local), get("joint", local)
        overlap.append(
            [
                model,
                *[
                    (failed * (x == i) * (y == j)).sum()
                    for i, j in [(1, 1), (1, 0), (0, 1), (0, 0)]
                ],
            ]
        )
        for is_clean in [False, True]:
            m, p = [get(name, local, is_clean) for name in ["task_mean", "per_task"]]
            controls.append(
                [
                    model,
                    "clean" if is_clean else "changed",
                    count(np.broadcast_to(clean, m.shape) if is_clean else base),
                    "—" if is_clean else count(get("task_reference", local)),
                    count(m),
                    count(p),
                    by_task(p - m),
                ]
            )
        baseline = get("original", all_changes)
        single = get("per_change", all_changes)
        for method in ("original", "per_change", "shared"):
            a = get(method, all_changes)
            source.append(
                [
                    model,
                    method,
                    count(a[:, :, 0]) if libero else "—",
                    count(a[:, :, -2]),
                    count(a[:, :, -1]),
                    count(a),
                    "—" if method == "per_change" else count(get(method, ["clean"])),
                    by_task(a - single) if method == "shared" else "—",
                    by_task(a - baseline) if method == "shared" else "—",
                ]
            )
        for conditions in [[z] for z in all_changes] + [all_changes, ["clean"]]:
            b, m, p = [
                get(name, conditions) for name in ["original", "shared_mean", "shared"]
            ]
            shared.append(
                [
                    model,
                    conditions[0] if len(conditions) == 1 else "all changes",
                    count(b),
                    count(m),
                    count(p),
                    by_task(p - m),
                ]
            )
    return {
        "Joint edits (Tables 3 and 9)": table(
            [
                "Policy",
                "Method",
                "Changed",
                "Gains",
                "Recovered",
                "Losses",
                "Clean",
                "Joint − per task",
            ],
            deployment,
        ),
        "Eight source tasks (Tables 5 and 9)": table(
            [
                "Policy",
                "Method",
                "Blur",
                "Shadow",
                "Occlusion",
                "All",
                "Clean",
                "Shared − per change",
                "Shared − original",
            ],
            source,
        ),
        "Recovery overlap (Figure 4)": table(
            ["Policy", "Both", "Source only", "Joint only", "Neither"], overlap
        ),
        "Task-specific controls (Table 7)": table(
            [
                "Policy",
                "Input",
                "Original",
                "Mean reference",
                "Mean residual",
                "Matched",
                "Matched − mean residual",
            ],
            controls,
        ),
        "Shared controls (Table 8)": table(
            [
                "Policy",
                "Input",
                "Original",
                "Mean residual",
                "Matched",
                "Matched − mean residual",
            ],
            shared,
        ),
    }


def _transfer(values, tasks, methods, inp):
    """Align the same starts across all methods. Return [method, task, start]."""
    return np.array(
        [
            [
                [
                    values[j, s, seed, inp][m]
                    for s, seed in zip(t["test"], [75101, 75113], strict=True)
                ]
                for j, t in enumerate(tasks)
            ]
            for m in methods
        ]
    )


def transfer():
    methods = ["original", "protected", "unprotected", "pixel"]
    rows = read(
        "transfer",
        592,
        methods,
        ["model", "task", "start", "seed", "condition", "input"],
    )
    total, detail, both = [], [], []
    for model in MODELS:
        for z in (
            ["shadow", "occlusion"]
            if model == MODELS[-1]
            else ["blur", "shadow", "translation"]
        ):
            tasks = TASKS["metaworld_test" if model == MODELS[-1] else "libero90_test"]
            values = {
                (r["task"], r["start"], r["seed"], r["input"]): r
                for r in rows
                if (r["model"], r["condition"]) == (model, z)
            }

            x, c = (_transfer(values, tasks, methods, inp) for inp in [z, "clean"])
            total.append([model, z, *map(count, x), *map(count, c)])
            both.append([model, z, *map(count, x * c)])
            d = x[1] - x[0]
            sign = np.sign(d.sum(1))
            lost = c[0] * (1 - x[0])
            detail.append(
                [
                    model,
                    z,
                    by_task(d, 757677 if z == "blur" else 808182),
                    *[(sign == i).sum() for i in (1, 0, -1)],
                    count(x[1][lost == 1]),
                    *[count(a[c[0] == 1]) for a in c[1:3]],
                ]
            )
    return {
        "Transfer to new tasks (Table 4)": table(
            ["Policy", "Change", *methods, *["clean " + m for m in methods]], total
        ),
        "Success on both inputs from the same start (Figure 3)": table(
            ["Policy", "Change", *methods], both
        ),
        "Transfer details (Table 10)": table(
            [
                "Policy",
                "Change",
                "Protected − original",
                "Up",
                "Tied",
                "Down",
                "Recovered",
                "Retained (protected)",
                "Retained (unprotected)",
            ],
            detail,
        ),
    }


def report():
    sections = {
        "Rotation (Tables 2 and 9)": "\n\n".join(rotation(False)),
        "Pairing controls (Tables 6 and 9)": "\n\n".join(rotation(True)),
        **joint(),
        **transfer(),
    }
    lines = [
        "# Recomputed results",
        "Successes are counts over paired trials. Differences are in percentage points with 95% bootstrap intervals. See the [outcome guide](README.md) for definitions.",
    ]
    for title, body in sections.items():
        lines.extend(["## " + title, body])
    return "\n\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare the report to the checked-in tables",
    )
    args = parser.parse_args()
    text = report()
    if args.check:
        if text != (ROOT / "tables.md").read_text():
            raise SystemExit("Recomputed results differ from results/tables.md")
        print("All recomputed tables and figure counts match results/tables.md.")
    else:
        print(text, end="")
