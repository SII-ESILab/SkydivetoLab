# What changes when the agent sees the procedure?

In the 24 cap-removal runs with the goal alone, two first replies named Open grippers and three pointed to it. With the ordered procedure, all 24 named it but only 17 pointed to it. We compare the same six systems, two seeds and two dispatch methods. Every pair has the same menu. Initial image hashes match in 22 pairs and the maximum channel difference is one in the other two. This is a retrospective comparison of separately collected trials.

## How long do replies follow the supplied order?

The reference order is Open grippers, Approach cap, Grip cap, Lift to workspace, Support tube, Grip tube, Unscrew and Submit. Count consecutive matches from turn one. Stop at the first mismatch, invalid response or missing turn. A coordinate between buttons misses. We keep repetitions and retries. The dispatched choice is the letter in ID runs and the pointed button in XY runs. A choice can match even if the controller later rejects it.

| Condition and field | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Goal, letter | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Goal, point | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Goal, dispatched | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Procedure, letter | 24 | 16 | 16 | 16 | 15 | 15 | 13 | 13 |
| Procedure, point | 17 | 13 | 12 | 12 | 11 | 10 | 8 | 8 |
| Procedure, dispatched | 20 | 16 | 16 | 16 | 15 | 14 | 13 | 13 |

The letter sequence matches for longer with the procedure in all 24 pairs. Points improve in 17, tie in six and fall behind in one. Dispatched choices improve in 20 and tie in four. Later replies reflect the screens and controller feedback the agent actually received.

## Exact sequences and successful runs

Counts are out of two seeds per method. All goal-only runs fail and none follows the first two steps. The table shows procedure runs. The exact columns count eight dispatched choices in order.

| System | Exact ID | Passed ID | Exact XY | Passed XY |
|---|---:|---:|---:|---:|
| Qwen3-VL-Plus | 0 | 1 | 0 | 1 |
| DeepSeek-V4.1-Flash-1214 | 1 | 1 | 0 | 0 |
| Gemini 3.1 Flash Lite | 2 | 2 | 2 | 2 |
| Qwen4-Max | 1 | 2 | 2 | 2 |
| GLM-5.4 | 2 | 2 | 0 | 0 |
| Kimi K3.1 Pro | 2 | 2 | 1 | 1 |
| Total | 8 | 10 | 5 | 6 |

All 13 exact sequences pass. Three additional runs pass after deviations. Qwen3-VL-Plus opens the grippers four times in each seed 212 run. Qwen4-Max returns an invalid response at turn seven in the ID run on that seed, then unscrews and submits. Prefix length measures adherence to the reference and does not replace the simulator score.

Five of seven XY histories that depart from the procedure name the expected button on the first departure but point elsewhere. Both fields depart in the other two. Of the four ID departures, three disagree with the order in both fields and one is invalid. The analysis adds no model calls.

Run `python3 scripts/verify_cap_prefix.py` to decode the [goal](../dist/research/screen-20261220/api-robots.json) and [procedure](../dist/research/screen-20261220/api-procedure.json) records. The script checks the baseline matches, scales every valid point to the original screen, and reports counts by method and system.
