# Running the robot experiments

Use the repository root as the working directory. The three steps are to collect observations with the original policy, fit one update, then evaluate the original and edited policies from the same starts. [tasks.json](tasks.json) fixes the task order and initial states. The commands run in one process on the CPU. Start with one task before collecting a full panel.

## Setup

Use separate Linux environments for the two simulators. The reference setup uses Python 3.12, PyTorch 2.15.0, LeRobot 0.7.1, Transformers 5.22.2 and headless OpenCV 4.14.0.94. Install a CPU build of PyTorch for your system. The simulator examples use Mesa software rendering with the OSMesa shared library. LIBERO-Plus also requires ImageMagick with MagickWand.

```bash
export CUDA_VISIBLE_DEVICES=""
export MUJOCO_GL=osmesa
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LP_NUM_THREADS=2
```

The [policy adapter](../wsp4vla/policy.py) downloads the specified checkpoint revision on first use. The original model configuration can also fetch a vision-language backbone or tokenizer. To use an existing snapshot pass `--checkpoint PATH` and optionally `--tokenizer PATH` to both commands. For offline operation cache the backbone as well.

| Profile | Checkpoint | Actions predicted / executed | Layer edited |
| --- | --- | ---: | --- |
| `smol-rotation` | [SmolVLA LIBERO](https://huggingface.co/lerobot/smolvla_libero/tree/1611e7bf8e0769ca05e39c7604fdee32a96dd82d) | 50 / 10 | Connector, 960 × 12,288 |
| `smol-libero90` | [SmolVLA LIBERO-90](https://huggingface.co/asdl-unist/smolvla_base-phase_libero-90_vlm_excluded/tree/3d26897f47c06b671b9c4060665b1fa2c9f02639) | 10 / 5 | Connector, 960 × 12,288 |
| `xvla-libero90` | [X-VLA LIBERO](https://huggingface.co/lerobot/xvla-libero/tree/8e6aeef01f634f5d3b5be4340328f19cc2c25a65) | 30 / 30 | Image projection, 1,024 × 2,048 |
| `smol-metaworld` | [SmolVLA Meta-World](https://huggingface.co/lerobot/smolvla_metaworld/tree/8d82bdf3487776404e5e863f585c9d5210b96d14) | 50 / 50 | Connector, 960 × 12,288 |

The implementation records projection inputs in bfloat16 and solves in float32. It uses one PyTorch thread for control and two for fitting. The dense SmolVLA fit forms a 12,288 × 12,288 matrix and needs several GB of host memory in addition to the model. Software versions, rendering, CPU kernels and rounding can affect full trajectories. The original rotation runs use a different compute backend. Use [the released outcomes](../results/) for exact comparisons with the paper.

## Meta-World

Install `python -m pip install -e ".[metaworld]"` in the Meta-World environment. This selects Meta-World 3.1.2 with MuJoCo 3.3.0. The policy takes a 480 × 480 scene image and a four-dimensional state.

### One task with shadow

```bash
python -m benchmarks.rollout collect smol-metaworld metaworld_joint \
  --tasks 0 --out runs/one
python -m benchmarks.fit smol-metaworld \
  --calibration runs/one/*.npz --changes shadow --out runs/shadow.safetensors

python -m benchmarks.rollout evaluate smol-metaworld metaworld_joint \
  --tasks 0 --inputs shadow clean --out runs/base.csv
python -m benchmarks.rollout evaluate smol-metaworld metaworld_joint \
  --tasks 0 --inputs shadow clean --update runs/shadow.safetensors --out runs/edited.csv
```

Compare `success` for matching `task`, `start`, `seed`, `degrees` and `input`. These six trials per policy correspond to three starts, each with two input conditions. The calibration seed is separate. Commands reject existing output files.

### One checkpoint for 16 tasks

```bash
python -m benchmarks.rollout collect smol-metaworld metaworld_joint --out runs/mw
python -m benchmarks.fit smol-metaworld --calibration runs/mw/*.npz \
  --changes shadow occlusion --out runs/mw-joint.safetensors
python -m benchmarks.rollout evaluate smol-metaworld metaworld_joint \
  --inputs clean shadow occlusion --update runs/mw-joint.safetensors --out runs/mw-joint.csv
```

For transfer to the 26 other tasks in Table 4, fit on the same `runs/mw` files with just one change at a time. Evaluate each resulting update on `metaworld_test` with that change and `clean`.

## LIBERO and LIBERO-90

In a new environment run `python -m pip install -e ".[robot]"`. This setup uses MuJoCo 3.3.7, robosuite 1.4.0 and the [LIBERO-Plus fork](https://github.com/sylvestf/LIBERO-plus). Keep the fork separate from your installed dependencies. The commands below prepare a fresh checkout and apply the NumPy and Gymnasium compatibility edits used for the study.

```bash
git clone https://github.com/sylvestf/LIBERO-plus.git runs/LIBERO-plus
git -C runs/LIBERO-plus checkout 4976dc30028e805ff8094b55501d532c48fec182
export PLUS="$PWD/runs/LIBERO-plus"
export PYTHONPATH="$PLUS:$PYTHONPATH"
export LIBERO_CONFIG_PATH="$PWD/runs/libero-config"
mkdir -p "$LIBERO_CONFIG_PATH"
base="$PLUS/libero/libero"
sed -i 's/np.fromstring(x.make_blob()/np.frombuffer(x.make_blob()/g; s/np.float_)/np.float64)/g' "$base/envs/env_wrapper.py"
sed -i 's/^import gym$/import gymnasium as gym/' "$base/envs/venv.py"
cat > "$LIBERO_CONFIG_PATH/config.yaml" <<EOF
benchmark_root: $base
bddl_files: $base/bddl_files
init_states: $base/init_files
datasets: $base/../datasets
assets: $base/assets
EOF
```

Download `assets.zip` from [Sylvest/LIBERO-plus](https://huggingface.co/datasets/Sylvest/LIBERO-plus/tree/main) and extract it into `$PLUS/libero/libero/` so that `$base/assets/` contains the assets. The `PYTHONPATH` setting must take precedence over the default `libero` package. Restore the environment variables if you open a new shell.

### Blur on 32 calibration tasks and 16 new tasks

Collect the shared reference frames once. Both LIBERO-90 models use the **same images collected with SmolVLA**. Each model computes its own features and update. Only the scene image changes. The wrist camera remains intact.

```bash
python -m benchmarks.rollout collect smol-rotation references --out runs/ref
python -m benchmarks.rollout collect smol-libero90 libero90_joint --out runs/lib90
python -m benchmarks.fit xvla-libero90 --calibration runs/lib90/*.npz \
  --reference runs/ref/*.npz --changes blur --out runs/blur.safetensors

python -m benchmarks.rollout evaluate xvla-libero90 libero90_joint \
  --inputs blur clean --update runs/blur.safetensors --out runs/blur-joint.csv
python -m benchmarks.rollout evaluate xvla-libero90 libero90_test \
  --inputs blur clean --update runs/blur.safetensors --out runs/blur-test.csv
```

Omit `--update` and use a new output path for the original policy. The `libero90_joint` evaluation uses new initial states of the calibration tasks. The `libero90_test` evaluation uses different tasks. Repeat the fit and evaluation with `smol-libero90` for the second model. The other Table 4 changes are `shadow` and `translation`.

### Camera rotation

The simulator generates the rotated view. On each calibration trajectory, the collector replays the actions from the same initial state with the original camera. It checks that the state and wrist image agree at every sampled step. A group contains the two starts for a task at one angle.

```bash
python -m benchmarks.rollout collect smol-rotation rotation --tasks 0 --out runs/rot
python -m benchmarks.fit smol-rotation --calibration runs/rot/000-*.npz \
  --reference runs/ref/*.npz --changes rotation --out runs/rot-0.safetensors
python -m benchmarks.rollout evaluate smol-rotation rotation --tasks 0 \
  --update runs/rot-0.safetensors --out runs/rot-0.csv
```

The evaluation covers +20°, −20°, +35°, −35° and the original camera. Repeat for indices 0–11. For the source update, collect `development` with `smol-rotation` and fit all six files together. For angle-matched transfer, apply each donor task's own update to the task named in its `transfer_to` field. For the pairing controls add `--fresh` to evaluation for every method, including the original policy.

## Controls and data format

| Goal | Fit settings |
| --- | --- |
| Task-specific | Supply files for just one task. For fixed cameras, use one change per edit. |
| Joint | Supply all task files to one fit. Separate names after `--changes` give multiple changed copies of each frame. |
| Eight source tasks in Table 5 | Collect `libero90_source` with `smol-rotation` or `metaworld_source` with `smol-metaworld`. Fit X-VLA on blur, shadow and occlusion, or SmolVLA on shadow and occlusion. Evaluate on the corresponding `_joint` split. |
| No protection | Add `--unprotected`. Keep the same LIBERO reference files for the ridge scale. |
| Mean controls | Add `--target mean_reference` or `--target mean_residual`. Both average over frames within a group, keeping token positions separate. |
| Rotation controls | Use `--modified` for unit protection and the mean diagonal of the input Gram matrix as the ridge. Use `--shuffle 1` or `--shuffle 2` for the two target permutations. |
| Image correction | Pass `--image-control` to the fit command with one change, no reference files and an `.npz` output. Pass `--image-control FILE.npz` to evaluation on both clean and changed inputs. |

The collector writes one NumPy archive per task and view. To supply existing data, save `scene` as RGB uint8 `[N,H,W,3]`, `state` as float32 `[N,D]`, and `task` as a scalar Unicode instruction. LIBERO also requires `wrist` with the same image shape and eight-dimensional states. For rotation add `changed` with aligned images and integer `index` and `view` for the shuffles. The fixed-camera code constructs perturbations from `scene`. A clean reference is only used during fitting.

For the paper settings, the reference set contains 54 frames. LIBERO-90 uses 256 calibration frames, and Meta-World uses 125 across its 16 tasks. The original rotation calibration uses 767 pairs. Simulator or policy differences can change the number of sampled frames. The [result guide](../results/README.md) explains the distinct calibration and test panels.
