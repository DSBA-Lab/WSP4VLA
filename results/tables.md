# Recomputed results

Successes are counts over paired trials. Differences are in percentage points with 95% bootstrap intervals. See the [outcome guide](README.md) for definitions.

## Rotation (Tables 2 and 9)

| Method | Rotated | Clean | Kept on rotation | Lost | Gained |
| --- | --- | --- | --- | --- | --- |
| original | 572/960 | 205/240 | 572 | 0 | 0 |
| source | 557/960 | 193/240 | 432 | 140 | 125 |
| angle_matched | 527/960 | 209/240 | 420 | 152 | 107 |
| matched | 746/960 | 217/240 | 514 | 58 | 232 |
| modified | 755/960 | 213/240 | 517 | 55 | 238 |

| Method | Baseline | Rotated Δ (pp) [95% CI] |
| --- | --- | --- |
| matched | original | +18.1 [8.0, 27.4] |
| matched | source | +19.7 [10.1, 28.4] |
| matched | modified | -0.9 [-4.4, 2.3] |

## Pairing controls (Tables 6 and 9)

| Method | Rotated | Clean | Kept on rotation | Lost | Gained |
| --- | --- | --- | --- | --- | --- |
| original | 83/144 | 30/36 | 83 | 0 | 0 |
| shuffle1 | 83/144 | 31/36 | 55 | 28 | 28 |
| shuffle2 | 90/144 | 32/36 | 56 | 27 | 34 |
| mean_reference | 101/144 | 31/36 | 64 | 19 | 37 |
| matched | 117/144 | 32/36 | 76 | 7 | 41 |

| Method | Baseline | Rotated Δ (pp) [95% CI] |
| --- | --- | --- |
| matched | shuffled | +21.2 [11.5, 30.9] |
| matched | mean_reference | +11.1 [0.7, 22.9] |
| mean_reference | shuffled | +10.1 [0.7, 20.5] |

## Joint edits (Tables 3 and 9)

| Policy | Method | Changed | Gains | Recovered | Losses | Clean | Joint − per task |
| --- | --- | --- | --- | --- | --- | --- | --- |
| xvla-libero90 | original | 8/64 | 0 | 0 | 0 | 62/64 | — |
| xvla-libero90 | per_task | 44/64 | 37 | 37 | 1 | 62/64 | — |
| xvla-libero90 | joint | 50/64 | 42 | 41 | 0 | 63/64 | +9.4 [-4.7, 23.4] |
| smol-metaworld | original | 20/96 | 0 | 0 | 0 | 31/48 | — |
| smol-metaworld | per_task | 46/96 | 27 | 23 | 1 | 58/96 | — |
| smol-metaworld | joint | 29/96 | 17 | 15 | 8 | 30/48 | -17.7 [-28.1, -8.3] |

## Eight source tasks (Tables 5 and 9)

| Policy | Method | Blur | Shadow | Occlusion | All | Clean | Shared − per change | Shared − original |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| xvla-libero90 | original | 8/64 | 61/64 | 61/64 | 130/192 | 62/64 | — | — |
| xvla-libero90 | per_change | 23/64 | 60/64 | 60/64 | 143/192 | — | — | — |
| xvla-libero90 | shared | 25/64 | 62/64 | 59/64 | 146/192 | 61/64 | +1.6 [0.0, 3.1] | +8.3 [2.6, 14.1] |
| smol-metaworld | original | — | 5/48 | 15/48 | 20/96 | 31/48 | — | — |
| smol-metaworld | per_change | — | 10/48 | 14/48 | 24/96 | — | — | — |
| smol-metaworld | shared | — | 10/48 | 13/48 | 23/96 | 24/48 | -1.0 [-7.3, 5.2] | +3.1 [-11.5, 18.8] |

## Recovery overlap (Figure 4)

| Policy | Both | Source only | Joint only | Neither |
| --- | --- | --- | --- | --- |
| xvla-libero90 | 16 | 1 | 25 | 12 |
| smol-metaworld | 6 | 1 | 9 | 29 |

## Task-specific controls (Table 7)

| Policy | Input | Original | Mean reference | Mean residual | Matched | Matched − mean residual |
| --- | --- | --- | --- | --- | --- | --- |
| xvla-libero90 | changed | 8/64 | 32/64 | 35/64 | 44/64 | +14.1 [3.1, 26.6] |
| xvla-libero90 | clean | 62/64 | — | 62/64 | 62/64 | +0.0 [0.0, 0.0] |
| smol-metaworld | changed | 20/96 | 35/96 | 35/96 | 46/96 | +11.5 [4.2, 20.8] |
| smol-metaworld | clean | 62/96 | — | 60/96 | 58/96 | -2.1 [-7.3, 2.1] |

## Shared controls (Table 8)

| Policy | Input | Original | Mean residual | Matched | Matched − mean residual |
| --- | --- | --- | --- | --- | --- |
| xvla-libero90 | blur | 8/64 | 17/64 | 25/64 | +12.5 [3.1, 23.4] |
| xvla-libero90 | shadow | 61/64 | 61/64 | 62/64 | +1.6 [0.0, 4.7] |
| xvla-libero90 | occlusion | 61/64 | 59/64 | 59/64 | +0.0 [-4.7, 4.7] |
| xvla-libero90 | all changes | 130/192 | 137/192 | 146/192 | +4.7 [1.0, 8.9] |
| xvla-libero90 | clean | 62/64 | 63/64 | 61/64 | -3.1 [-7.8, 0.0] |
| smol-metaworld | shadow | 5/48 | 8/48 | 10/48 | +4.2 [-4.2, 12.5] |
| smol-metaworld | occlusion | 15/48 | 13/48 | 13/48 | +0.0 [-10.4, 12.5] |
| smol-metaworld | all changes | 20/96 | 21/96 | 23/96 | +2.1 [-4.2, 8.3] |
| smol-metaworld | clean | 31/48 | 32/48 | 24/48 | -16.7 [-33.3, -2.1] |

## Transfer to new tasks (Table 4)

| Policy | Change | original | protected | unprotected | pixel | clean original | clean protected | clean unprotected | clean pixel |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| xvla-libero90 | blur | 0/32 | 21/32 | 18/32 | 0/32 | 32/32 | 32/32 | 28/32 | 32/32 |
| xvla-libero90 | shadow | 30/32 | 31/32 | 31/32 | 32/32 | 32/32 | 32/32 | 32/32 | 31/32 |
| xvla-libero90 | translation | 13/32 | 15/32 | 29/32 | 30/32 | 32/32 | 32/32 | 10/32 | 6/32 |
| smol-libero90 | blur | 5/32 | 10/32 | 2/32 | 6/32 | 11/32 | 10/32 | 4/32 | 11/32 |
| smol-libero90 | shadow | 7/32 | 9/32 | 9/32 | 6/32 | 11/32 | 9/32 | 5/32 | 6/32 |
| smol-libero90 | translation | 14/32 | 8/32 | 9/32 | 8/32 | 11/32 | 11/32 | 6/32 | 8/32 |
| smol-metaworld | shadow | 8/52 | 14/52 | 12/52 | 15/52 | 24/52 | 24/52 | 10/52 | 19/52 |
| smol-metaworld | occlusion | 9/52 | 15/52 | 13/52 | 10/52 | 24/52 | 21/52 | 17/52 | 23/52 |

## Success on both inputs from the same start (Figure 3)

| Policy | Change | original | protected | unprotected | pixel |
| --- | --- | --- | --- | --- | --- |
| xvla-libero90 | blur | 0/32 | 21/32 | 16/32 | 0/32 |
| xvla-libero90 | shadow | 30/32 | 31/32 | 31/32 | 31/32 |
| xvla-libero90 | translation | 13/32 | 15/32 | 9/32 | 6/32 |
| smol-libero90 | blur | 3/32 | 5/32 | 0/32 | 3/32 |
| smol-libero90 | shadow | 7/32 | 6/32 | 4/32 | 4/32 |
| smol-libero90 | translation | 7/32 | 4/32 | 2/32 | 1/32 |
| smol-metaworld | shadow | 6/52 | 13/52 | 6/52 | 11/52 |
| smol-metaworld | occlusion | 6/52 | 11/52 | 9/52 | 8/52 |

## Transfer details (Table 10)

| Policy | Change | Protected − original | Up | Tied | Down | Recovered | Retained (protected) | Retained (unprotected) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| xvla-libero90 | blur | +65.6 [46.9, 84.4] | 13 | 3 | 0 | 21/32 | 32/32 | 28/32 |
| xvla-libero90 | shadow | +3.1 [-6.2, 12.5] | 2 | 13 | 1 | 2/2 | 32/32 | 32/32 |
| xvla-libero90 | translation | +6.2 [-6.2, 18.8] | 3 | 12 | 1 | 3/19 | 32/32 | 10/32 |
| smol-libero90 | blur | +15.6 [-3.1, 37.5] | 5 | 9 | 2 | 3/8 | 8/11 | 2/11 |
| smol-libero90 | shadow | +6.2 [-6.2, 18.8] | 3 | 12 | 1 | 1/4 | 8/11 | 2/11 |
| smol-libero90 | translation | -18.8 [-34.4, -3.1] | 1 | 8 | 7 | 0/4 | 10/11 | 4/11 |
| smol-metaworld | shadow | +11.5 [-1.9, 25.0] | 6 | 18 | 2 | 6/18 | 18/24 | 9/24 |
| smol-metaworld | occlusion | +11.5 [-1.9, 26.9] | 7 | 16 | 3 | 8/18 | 19/24 | 13/24 |
