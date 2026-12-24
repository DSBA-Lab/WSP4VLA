# WSP4VLA

**Cross-Task Generalization in Weight Space Programming for Vision-Language-Action Models**

Hankyeol Kim, Jinwoo Park, Woojun Lee, Jaeik Park, and Pilsung Kang<br>
[DSBA Lab](https://dsba.snu.ac.kr/), Seoul National University

[Project page and robot replays](https://dsba-lab.github.io/WSP4VLA/) · [Recomputed results](results/tables.md) · [Benchmark guide](benchmarks/) · [Citation](#citation)

Can a robot reuse a weight editing program across tasks? We study an LLM-written program that adjusts one visual projection in SmolVLA or X-VLA. The program uses pairs of clean and perturbed observations of the same physical state. It needs no expert actions. At deployment the robot runs the edited policy on its current observations.

**Reusing the program and copying its output give different results.** Under camera rotation, running the program on each task raises success from 572 to 746 of 960 trials. Copying the source update gives 557. A single edit can also serve multiple tasks. For example, an X-VLA edit fitted on 32 LIBERO-90 tasks restores 21 of 32 successes lost to blur on 16 other tasks. Results vary across conditions, including a decline for SmolVLA under translation.

## Check the published results

From the repository root, recompute the reported success counts, paired comparisons and bootstrap intervals with NumPy. This path uses [per-trial outcomes](results/) and requires no simulator or model downloads.

```bash
git clone https://github.com/DSBA-Lab/WSP4VLA.git
cd WSP4VLA
python -m pip install "numpy>=1.26"
python results/reproduce.py --check
```

Omit `--check` to print the report. [The outcome guide](results/README.md) maps the CSV files to Tables 2–10 and Figures 3–4 and explains the denominators.

## Try a joint edit

Use Python 3.11 or later in a virtual environment. The small example runs on the CPU with synthetic features. It fits one edit on two groups and measures projection error on a third.

```bash
python -m pip install -e .
python examples/toy.py
```

For your own policy, capture tokens immediately **before** the linear projection. Use an output-by-input weight matrix and feature arrays of shape `[frames, tokens, input_dim]`. Each clean frame must line up with its changed copies.

```python
from wsp4vla import Calibration, fit

groups = [
    Calibration(clean_a, [blurred_a], wrist_a),
    Calibration(clean_b, [blurred_b], wrist_b),
]
delta = fit(weight, groups)
edited_weight = (weight.float() + delta).to(weight.dtype)
```

`fit` returns an additive update and leaves the original weight intact. A single group gives a task-specific edit. For several groups, the program pools the regression statistics and solves one system. The protection term limits changes to the projection on clean scene and wrist inputs. A ridge penalty limits the size of the update. The [solver](wsp4vla/edit.py) implements Equations 1–3.

## Run a robot benchmark

The [benchmark guide](benchmarks/README.md) covers environment setup, camera pairing, checkpoint revisions, task splits and commands for collecting frames, fitting an update and running a policy. The [policy adapter](wsp4vla/policy.py) checks the original projection before applying a saved update. The [image controls](wsp4vla/vision.py) leave the weights unchanged.

The repository contains the selected editing rule and its controls. Running them requires no live LLM session. Obtain model checkpoints and simulation assets from their respective providers. The release excludes model weights, raw trajectories and private editor sessions.

## Test the implementation

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python results/reproduce.py --check
```

The tests compare the Cholesky solver with a direct least-squares solution and check input pairing, protection, checkpoint compatibility, split integrity and image controls.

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
