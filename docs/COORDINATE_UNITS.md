# When a correct button name produces the wrong action

[Inspect all 48 pairs](https://haochengwang23.github.io/SkydivetoLab/results.html#coordinates) · [Earlier robot and instrument runs](SCREEN_STUDIES.md)

A policy emits a letter and a point on a 1024 × 640 screen. A letter dispatcher uses the letter alone. A point dispatcher clicks the decoded coordinates, even when the letter disagrees. We asked whether explicitly requesting image pixels helps models ground an **already named** operation, then tested the two interfaces in a small closed-loop pilot.

## What prompted this test

In the [archived development traces](../dist/research/coordinates-20261220/historical.json) we measured how often a valid point landed on the button the model named. The original 0–1000 decoder hit 12 of 73 GLM-5.4 responses. Reading those same numbers as pixels would yield 72 of 73. The pattern also held for first turns (5 vs 8 of 8), distinct coordinates within a run (12 vs 71 of 72), and the procedure condition (3 vs 33 of 33). For Qwen4-Max the count fell from 78 to 0 of 78. Changing the decoder in isolation would therefore break some models.

A second diagnostic fits a line from predicted y to the named button's vertical center on the other baseline seed, retaining normalized x. We freeze that line for both conditions on the held-out seed. GLM-5.4 reaches 63 of 73 on the baseline. These retrospective comparisons measure internal agreement. They cannot establish which action was correct or predict the states that a different click would have produced. All earlier scores stand.

## Same image, new responses

We crossed two scene seeds with two menu permutations (211 and 212) for lifting and releasing a tube and supporting a tube and unscrewing its cap. Eight scripted controls passed. At a fixed scene, all 34 paired joint states matched, but only 15 of 34 camera crops were byte-identical. We therefore fixed the left 704 columns per scene and the right 320 per menu before testing. All 16 selected image hashes are distinct and match across models and conditions.

Each [screen trial](../dist/research/coordinates-20261220/screens.json) supplies the requested operation with no history. The normalized condition maps x and y to round(x × 1023 / 1000) and round(y × 639 / 1000). The pixel condition uses the integers directly. We score a point inside the requested rectangle, edges included. The letter is a separate check. One malformed Qwen reply counts as a miss on both measures. No retries were used.

| Model | Point hits, grid → pixels | Letter hits, grid → pixels | Gained | Lost |
|---|---:|---:|---:|---:|
| GLM-5.4 | 2 → 15 | 16 → 15 | 13 | 0 |
| Qwen4-Max | 15 → 16 | 15 → 16 | 1 | 0 |
| DeepSeek-V4.1-Flash-1214 | 10 → 10 | 16 → 16 | 4 | 4 |

Each count is out of 16. Gains and losses compare the same screen under both instructions. The 96 independent requests used 76,272 reported tokens. Repeated menus and operations limit the diversity of these comparisons.

## A new scene with point dispatch

For the [six simulated transfer episodes](../dist/research/coordinates-20261220/transfer.json) we used scene 213, menu 211, a 14-turn limit and a 180-second limit. The agent chose the next operation. We changed the instruction and decoder together. Only the point drove the robot.

| Model | Grid | Pixels |
|---|---|---|
| GLM-5.4 | Premature submit, turn 2 | Passed, turn 8 |
| Qwen4-Max | Passed, turn 8 | Passed, turn 9 |
| DeepSeek-V4.1-Flash-1214 | No submission in 14 turns | Premature submit, turn 4 |

On turn 2 GLM named F (grip). Its grid point (860, 397) decoded to (880, 254) on D (submit). In the pixel run (861, 396) hit F. The pilot used 45 requests and 35,712 reported tokens. One pair per model illustrates an execution path. It cannot estimate a success rate across scenes.

## Recompute locally

Run `python3 scripts/verify_coordinates.py` from the repository root with the standard library. It checks the saved layouts against the older traces, refits the calibration, groups image hashes, decodes all points and checks the recorded outcomes. It makes no API calls. The website reconstructs menus from rectangles. The verifier operates on published records and does not regenerate model replies.

With the existing AutoBio development environment, run `python scripts/robot_layout_controls.py /tmp/fresh-controls` using a new directory, then `python scripts/freeze_layout.py /tmp/fresh-controls` to derive all 68 stage images. Renderer differences may change hashes between machines.

## Does menu order matter more than repeating a query?

DeepSeek gained four hits and lost four on the first set of screens. We froze four new shuffled blocks with one request per image and instruction in each block. These [128 fresh responses](../dist/research/coordinates-20261220/repeats.json) exclude the original draws. The 16 image hashes, targets, prompts, decoding settings and model snapshot are unchanged. All requests returned, using 71,387 reported tokens. All 128 named the correct letter.

A pair disagrees if exactly one decoded point lands on the target. For identical inputs we compare the six unordered pairs among four draws on each of 16 screens. For an intervention, we hold the operation and the other factor fixed. Eight pairs of screens give 16 combinations each. Changing the menu also moves the target row. The cameras and menus are each sampled at two settings, so the estimates describe this panel.

| Change | 0–1000 grid | Image pixels |
|---|---:|---:|
| None, repeat the same screen | 34/96 (35.42%) | 30/96 (31.25%) |
| Scene only | 44/128 (34.38%) | 40/128 (31.25%) |
| Menu only | 76/128 (59.38%) | 42/128 (32.81%) |

The grid menu contrast exceeds the repeat rate by 23.96 percentage points. The pixel gap is 1.56 points. When we restrict comparisons to matching block numbers, grid disagreements are 10/32 across scenes and 18/32 across menus. Pixel disagreements are 8/32 and 12/32. Pairs reuse responses and cannot be counted as independent trials.

| Instructed target | Grid hits | Pixel hits |
|---|---:|---:|
| Lift tube | 9/16 | 13/16 |
| Release tube | 12/16 | 15/16 |
| Support tube | 10/16 | 4/16 |
| Unscrew cap | 9/16 | 10/16 |
| All targets | 40/64 | 42/64 |

The small total change hides opposite shifts on lifting and supporting. Hit outcomes varied over repeats on ten of 16 grid screens and nine of 16 pixel screens. One response placed x outside the menu. The signed vertical errors in the data use decoded y minus the center of the instructed row, in pixels. They alone do not define a hit.

Run `python3 scripts/verify_replicates.py` after `python3 scripts/verify_coordinates.py`. Each row's `source` indexes the earlier screen record for its stimulus, and `block` identifies the new shuffle. The script rechecks model settings and image hashes against that record, then recomputes all pair counts and per-screen medians from the new points. [Explore the repeats by operation](https://haochengwang23.github.io/SkydivetoLab/results.html#repeats).
