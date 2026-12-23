# What changes when the robot follows the same answers differently?

[Explore 108 recorded runs](https://haochengwang23.github.io/SkydivetoLab/results.html#dispatch). Nine systems attempted two transfer scenes, two cap removal scenes and the same two cap scenes with written steps. In one live run the controller followed clicks. In a second run it followed letters. We replayed each recording under both controls. After a different action the recording still contains answers to the original screens.

| Control during the live run | Passed both ways | Passed live, failed on switching | Failed live, passed on switching | Failed both ways |
| --- | ---: | ---: | ---: | ---: |
| Click | 22 | 1 | 2 | 29 |
| Letter | 20 | 15 | 0 | 19 |

Of the 31 failed click runs, 2 passed when the controller followed letters. In the opposite direction, 15 of the 35 successful letter runs failed when replayed by click. The controller can change what later replies do. For example, GPT-5.6 Terra missed Grip in the second transfer scene and tried again. The retry completed the grasp in the live run. When the controller used letters it executed Grip twice and the transfer failed.

## Reproduce the comparison

Run `python3 scripts/verify_dispatch.py`, `python3 scripts/verify_gpt_panel.py` and `python3 scripts/verify_panel_replays.py` from the repository root. The last command prints results by task and original control. The two GPT-5.6 configurations add [24 replays](../dist/research/gpt-replay-20261220.json) linked by file hash and zero-based index to the [goal-only](../dist/research/gpt-panel-20261220.json) and [guided](../dist/research/gpt-guided-20261220.json) runs.

GPT-6.3 Astra adds [12 replays](../dist/research/astra-replay-20261221.json) of [12 recorded runs](../dist/research/gpt-astra-20261220.json). All 100 clicks hit the named button. Both controls therefore execute the same actions, including the rejected approach in the failed cap run.

To replay those 36 recordings in a configured AutoBio environment, run `python3 scripts/replay_gpt.py /tmp/gpt-replay-new` with an unused directory. This took 48 simulations because identical schedules within a recording share a result. The solver issued two gimbal lock warnings. All 36 original controls reproduced the accepted actions, submission and verdict. No additional model calls were made.

## Original six-model study including the gap rule

[Explore the first six models](https://haochengwang23.github.io/SkydivetoLab/results.html#dispatch). The [replay data](../dist/research/dispatch-20261220.json) link to the [original runs](../dist/research/screen-20261220/api-robots.json) and [procedure follow-up](../dist/research/screen-20261220/api-procedure.json) by source and cell. Run `python3 scripts/verify_dispatch.py` from this repository to recompute the selected buttons and verify the event and outcome summaries offline.

## What was held fixed

Each valid reply names a letter and gives a point on a 0–1000 grid. On a fresh AutoBio scene with the original seed we dispatched each recorded reply by one rule throughout.

- **XY** rounds the scaled coordinates to the nearest pixel on the 1024 × 640 screen. A point outside the buttons does nothing.
- **Fill gaps** gives each button the four nearest pixels of the eight-pixel gap to the neighboring row. The panel's outer boundary stays fixed.
- **ID** executes the operation assigned to the letter. Invalid replies remain invalid.

Replays stop when the controller receives Submit or exhausts the recorded replies. A pass requires both submission and the original simulator predicate. No model is queried after a path diverges. The new states can make later answers inappropriate. This measures sensitivity of recorded paths to the control rule. It cannot predict a live agent's response to a new screen.

We ran 125 MuJoCo 3.3.0 simulations, sharing identical schedules only within the same source trace. All 72 original-rule replays reproduce the accepted operations, simulated timestamps, intermediate predicates, submissions and results. The log retains controller exceptions. Twelve rejected operations in two early traces had been reported as invalid output. In replay all twelve raised AttributeError. Original scores are unchanged. Interrupted compute jobs resumed at the first missing output for each worker. The recorded protocol hash identifies the initial runner. The [serial runner](../scripts/replay_dispatch.py) uses the same dispatch and simulation logic with different worker recycling. In a configured AutoBio environment use `python3 scripts/replay_dispatch.py /tmp/dispatch-new` with an unused output directory for the primary simulation.

## Passes among 12 traces in each group

| Original condition | XY | Fill gaps | ID |
| --- | ---: | ---: | ---: |
| Transfer by XY | **6** | 6 | 7 |
| Transfer by ID | 5 | 5 | **11** |
| Cap removal by XY | **0** | 0 | 0 |
| Cap removal by ID | 0 | 0 | **0** |
| Cap removal with procedure by XY | **6** | 6 | 6 |
| Cap removal with procedure by ID | 5 | 5 | **10** |

Filling gaps changed 18 sequences without changing a single pass or failure. Switching ID traces to XY lost 11 of 21 successes. Going the other way rescued one XY trace. In transfer cell 34 the tube was already in the rack. Kimi named Submit but pointed at Approach.

## When only the cap moves

For transfer cell 10, Kimi named H (Lift) on turn three but the decoded point (879, 337) selected E (Transfer). The body was still in the source rack when the cap moved. The next Transfer was rejected. In the ID run the tube body ended 0.8 mm from the target horizontally. In the XY replay the cap ended 3.3 mm away while the tube body ended 333.3 mm away.

After inspecting that example, we repeated all 42 distinct transfer schedules and recorded positions after each dispatch. Under their original rules two of 24 transfer traces ended with the cap within 15 mm horizontally and the body more than 330 mm away (cells 0 and 1). Proximity of the cap is diagnostic only. AutoBio tests the body against a 15 mm horizontal tolerance and an 829–831 mm height window. The position arrays give the turn, horizontal body error, body height, horizontal cap error and distance between the two body origins in millimeters. Turn zero is initialization.

## Coordinate follow-up

We also read the original GLM-5.4 coordinates directly as pixels in 12 traces. Eleven schedules matched an existing replay of that trace. One new simulation was required for transfer cell 32. Three passed in total, one transfer and two cap removals with the procedure. This post hoc test is separate from the [new pixel prompts](COORDINATE_UNITS.md) and the three primary rules.

## Does the failure need a second Transfer?

[Compare the same scene across three scripts](https://haochengwang23.github.io/SkydivetoLab/results.html#triplets) or [download all measurements](../dist/research/triplets-20261220.json). We used the sequence from cell 10, varying the arm's initial pose and the source and target slots with 24 new seeds (1201–1224). One script kept Lift, one replaced it with Transfer so the operation occurred twice, and one deleted Lift so it occurred once. The simulator received identical subsequent commands even after controller errors. The three paths in each scene have identical recorded states through Grip. The two edited paths also match at the end of the first Transfer.

| Script | Submitted and passed, all 24 | Passed, 23 matched scenes | Cap near, body far | Rejected repeats | Body error, mm | Cap error, mm |
|---|---:|---:|---:|---:|---:|---:|
| Keep Lift | 24 | 23 | 0 | 0 | 0.92 (0.36–1.40) | 0.97 (0.19–1.83) |
| Replace Lift with Transfer | 0 | 0 | 17 | 19 | 408.35 (257.24–551.11) | 6.51 (0.92–263.02) |
| Delete Lift | 0 | 0 | 17 | 0 | 408.35 (257.26–551.11) | 6.61 (0.90–262.66) |

Only the first count uses all 24 scenes. The other columns use the same 23 matched scenes. Errors are median (minimum–maximum) horizontal distances at submission. The cap-only diagnostic uses a cap error below 15 mm and a body error of at least 15 mm. All 17 cases in both edited scripts have body errors above 330 mm. No edited run passes the original body check. The second Transfer raises AttributeError in 19 scenes, including all 17 cap-only cases. Deleting Lift produces the same 17 cases with no controller exceptions. Across these 23 pairs the largest difference in final cap error is 0.995 mm. The two scripts have different final state hashes in all 23 scenes.

### Numerical check

After MuJoCo reported unstable accelerations, we checked all records for a clock reversal between actions or a separation of the two origins above one meter. Both edits on seed 1210 meet both criteria. We retained the raw outcomes and excluded the full triplet from the distance comparison. Repeating all three paths with a per-step observer reproduced every recorded event. The first anomalous separation occurred at 4.574 s in both edits. The clock fell from 6.414 s to 0.002 s after replacement and from 6.416 s to 0.002 s after deletion. Distances on those paths have no physical interpretation.

### Reproduction

Run `python3 scripts/verify_triplets.py` to verify the schedules against cell 10, recompute the native predicate, compare states and reproduce both summaries. In an existing AutoBio environment with MuJoCo 3.3.0 run `python3 scripts/controller_triplets.py /tmp/new-triplets --seed 1203` for one triplet. To repeat the full set, run once per seed in a fresh process with the same output directory. The runner skips completed files. The JSON stores the original plan, script and source digests, all 72 runs and the numerical recheck. Each state digest covers generalized positions, velocities, controls and the target. The distance arrays report minimum, median and maximum in millimeters. These are fixed controller tests and do not change the agent leaderboard.
