<div align="center">

<img src="docs/favicon.svg" width="60" alt="WSP4VLA">

<h1>WSP4VLA: Cross-Task Generalization<br>in Weight Space Programming<br>for Vision-Language-Action Models</h1>

<b>Preprint</b> &nbsp;·&nbsp; Official PyTorch implementation

<b><a href="https://uye01.github.io/">Hankyeol&nbsp;Kim</a> &nbsp; Jinwoo&nbsp;Park &nbsp; <a href="https://woojunlee.me/">Woojun&nbsp;Lee</a> &nbsp; Jaeik&nbsp;Park &nbsp; <a href="https://dsba.snu.ac.kr/professor/">Pilsung&nbsp;Kang</a><sup>†</sup></b>

<a href="https://dsba.snu.ac.kr/"><img src="docs/assets/dsba.svg" width="22" height="22" alt="" align="absmiddle"> <b>DSBA Lab</b></a> &nbsp;·&nbsp; Seoul National University

<sub>† Corresponding author</sub>

<b><a href="https://dsba-lab.github.io/WSP4VLA/">Project page</a></b> &nbsp;·&nbsp;
<b><a href="results/tables.md">Results</a></b> &nbsp;·&nbsp;
<b><a href="#citation">Citation</a></b>

</div>

**TL;DR** One LLM-written program edits a single visual projection in SmolVLA and X-VLA.
With one shared update per visual change, success on new tasks rises in **7 of 8 settings**.
In three of those seven, success on clean images falls.

<p align="center">
  <a href="https://dsba-lab.github.io/WSP4VLA/#demo"><img src="docs/assets/robot-comparison.png" width="100%" alt="Both X-VLA policies receive blurred images. The original policy fails to place the book by step 400. The edited policy places the book in the back compartment at step 123."></a>
  <br>
  <sub><b>X-VLA on LIBERO-90.</b> The robot must place the book in the back compartment of the caddy.<br>
  Both policies receive blurred scene images. The frames on the right show the clear simulator view.
  <a href="https://dsba-lab.github.io/WSP4VLA/#demo">Replay both trials</a></sub>
</p>

## Method

In **Weight Space Programming**, a language model writes a program that computes a weight update.
On a new task, we can copy that update or run the same program on images from the new task.
We compare these choices over 960 trials across 12 LIBERO tasks with rotated cameras.

| SmolVLA under camera rotation | Images used for editing | Success rate |
| --- | --- | ---: |
| Original policy | None | 59.6% |
| Copy the update | Three source tasks | 58.0% |
| **Reuse the program** | **Each task's own images** | **77.7%** |

A **joint edit** lets multiple tasks share one policy. For each visual change, the program
pools image pairs from several tasks and computes a single update. We can then apply the
edited policy to tasks that supply no images for editing.

For example, the X-VLA policy in the replay uses one update for blur fitted on 32 LIBERO-90 tasks.
On 16 new tasks, it recovers **21 of 32** successes lost to blur and preserves **all 32** on clean inputs.

[Explore all eight settings](https://dsba-lab.github.io/WSP4VLA/#results) · [Compare recovery and retention](https://dsba-lab.github.io/WSP4VLA/#retention)

<details>
<summary><b>From image pairs to a weight update</b></summary>

1. **Match observations.** Pair a clean and a perturbed image of the same physical state. Use the original projection’s output on the clean image as the target for the perturbed image.
2. **Fit the correction.** Solve a regularized least-squares problem that brings the perturbed response closer to its target. Two penalties limit changes to clean responses and the size of the update.
3. **Apply the update.** Add the correction to the original projection. At test time the robot acts on its current observations without a clean reference image or an LLM.

The fit needs no expert action labels. [Inspect the image pairs](https://dsba-lab.github.io/WSP4VLA/#method) or [read the solver](wsp4vla/edit.py).

</details>

## Quick start

Use Python 3.11 or later in a virtual environment. The example runs on CPU with synthetic features.
It fits a joint edit on two tasks and measures projection error on a third.

```bash
git clone https://github.com/DSBA-Lab/WSP4VLA.git
cd WSP4VLA
python -m pip install -e .
python examples/toy.py
```

### Reproduce the paper results

Recompute success rates and paired bootstrap intervals from the released trial outcomes.
This requires only NumPy and runs without model downloads or a simulator.

```bash
python results/reproduce.py          # Print the report
python results/reproduce.py --check  # Compare it with the published tables
```

The [outcome guide](results/README.md) maps the four CSV files to Tables 2–10 and Figures 3–4.

### Run the robot experiments

Follow the [benchmark setup](benchmarks/README.md#setup) to install each simulator in its own
environment. The guides include checkpoint revisions, [task splits](benchmarks/tasks.json) and commands
to collect calibration frames, fit an update and evaluate the original and edited policies.

| Benchmark | Policy | Example |
| --- | --- | --- |
| LIBERO | SmolVLA | [Transfer across camera rotations](benchmarks/README.md#camera-rotation) |
| LIBERO-90 | X-VLA, SmolVLA | [Fit on 32 tasks and evaluate on 16 new tasks](benchmarks/README.md#blur-on-32-calibration-tasks-and-16-new-tasks) |
| Meta-World | SmolVLA | [Share one checkpoint across 16 tasks](benchmarks/README.md#one-checkpoint-for-16-tasks) |

The repository includes the selected editing program and [controls](benchmarks/README.md#controls-and-data-format).
No live LLM session is required. Model weights and simulator assets come from their original providers.

## Editing your own policy

Capture the input tokens to a linear visual projection. Each tensor has shape
`[frames, tokens, input_dim]`. Align the clean and changed frames within each task.
The wrist features are optional.

```python
from wsp4vla import Calibration, fit

task_a = Calibration(clean_a, [blurred_a], wrist_a)
task_b = Calibration(clean_b, [blurred_b], wrist_b)

delta = fit(weight, [task_a, task_b])
edited_weight = (weight.float() + delta).to(weight.dtype)
```

`weight` has shape `[output_dim, input_dim]`. The function returns an additive update and leaves
the original matrix unchanged. Use `fit(weight, [task_a])` for a task-specific edit.

## Code structure

```text
wsp4vla/
  edit.py          Projection solver and calibration targets
  policy.py        SmolVLA and X-VLA adapters, update storage and loading
  vision.py        Visual perturbations and image correction baselines
benchmarks/
  environments.py  LIBERO-Plus and Meta-World simulators
  rollout.py       Calibration collection and policy evaluation
  fit.py           Weight updates and image controls from saved frames
results/
  reproduce.py     Paired comparisons and bootstrap intervals
```

<details>
<summary><b>Run the tests</b></summary>

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

The tests check the solver against a direct least-squares solution and cover image pairing,
checkpoint compatibility, task splits and published results.

</details>

## Citation

```bibtex
@misc{kim2026wsp4vla,
  title  = {{WSP4VLA}: Cross-Task Generalization in Weight Space Programming
            for Vision-Language-Action Models},
  author = {Kim, Hankyeol and Park, Jinwoo and Lee, Woojun and Park, Jaeik and Kang, Pilsung},
  year   = {2026},
  note   = {Preprint},
  url    = {https://dsba-lab.github.io/WSP4VLA/}
}
```
