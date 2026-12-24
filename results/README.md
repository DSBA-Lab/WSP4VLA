# Recomputing the paper results

Run `python results/reproduce.py` from the repository root to generate the [report](tables.md). Use `--check` to compare every reported cell with the checked-in version. The script uses Python and NumPy. It reads success indicators from the original evaluations. A fresh simulation run is a separate procedure described in the [benchmark guide](../benchmarks/README.md).

| File | Records | Unit of observation | Paper |
| --- | ---: | --- | --- |
| [rotation.csv](rotation.csv) | 1,200 | One task, start, noise seed and camera angle across five methods | Tables 2 and 9 |
| [pairing.csv](pairing.csv) | 180 | The same design with new starts and different reference assignments | Tables 6 and 9 |
| [joint.csv](joint.csv) | 2,560 | One method and input for one task, start and noise seed | Tables 3, 5, 7–9 and Figure 4 |
| [transfer.csv](transfer.csv) | 592 | One test task, start, seed, calibration condition and input across four methods | Tables 4 and 10 and Figure 3 |

Each file uses `1` for success and `0` for failure. The `task` value is a zero-based index into [tasks.json](../benchmarks/tasks.json) within the relevant panel. The `id` field in the manifest is the simulator ID. `start` selects a LIBERO initial state or a Meta-World environment seed. `seed` controls noise for the action policy.

## Reading the panels

- **Rotation.** Use the `rotation` manifest. A zero angle marks a clean trial. `source` copies a single update from development tasks. `angle_matched` copies another evaluation task's update for the same set of angles. `matched` uses the task's own pairs. `modified` changes the two penalties. Pairing controls use the `fresh` starts. `shuffle1` and `shuffle2` independently permute clean targets within each task and angle. `mean_reference` averages clean features across frames at each token position. The shuffled comparison averages the two policies' scores.
- **Joint editing.** Use `libero90_joint` or `metaworld_joint`. `per_task` fits one task and change at a time. `joint` pools the calibration tasks. `per_change` and `shared` use the separate eight-task source split, with either one edit per change or one across changes. `task_reference` uses the mean reference. `task_mean` and `shared_mean` replace each target residual with the mean residual within its task and change.
- **Transfer.** Use `libero90_test` or `metaworld_test`. `protected` uses the full objective and `unprotected` drops the clean-input penalty. `pixel` corrects the image before passing it to the original policy. The blur controls are follow-up evaluations on the same starts.

In the last two files `condition` identifies the change associated with a trial and `input` identifies the image actually shown. When a change-specific edit faces clean inputs, `condition` retains its change label. A policy shared across changes has just one set of clean trials in `joint.csv`. This accounts for the 48 clean trials of the Meta-World joint policy versus 96 across the two task-specific policies per task. A dash in the report means no applicable comparison or no evaluation for that cell.

## Paired comparisons

A **gain** means that a method solves a changed trial the original policy fails. A **recovery** also requires original success from that start on clean inputs. **Retention** counts original clean successes that remain successful after editing. **Success on both inputs** requires the same method to solve both versions from the same start. A net success rate can increase even if some original successes disappear.

Intervals use 20,000 paired bootstrap samples. The rotation panel samples tasks within suites and then starts within tasks, keeping all seeds and views together. The pairing panel samples tasks and then starts. Fixed-camera comparisons sample complete tasks. The script uses separate random seeds for the original panels and follow-ups. These intervals describe variation across the sampled tasks and starts. They do not include variation across LLM sessions.

The report covers the main numerical tables and the two results figures. It does not reconstruct every exploratory analysis in the text or regenerate videos from success indicators.
