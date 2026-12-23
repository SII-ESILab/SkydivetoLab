# Does an early submission explain the difference between points and letters?

[Explore the four replays](https://haochengwang23.github.io/SkydivetoLab/results.html#submit-conflicts) or [inspect the records](../dist/research/mismatch-20261220.json).

Each valid response names a button and a point. Across 72 histories, following points (XY) passes 22 times and following letters (ID) passes 34 times. Does changing only how the controller handles Submit recover those 12 losses?

## Hold replies fixed and vary the rule

A Submit conflict means that one choice is Submit and the other is a different action or a miss. In the middle columns the controller executes the letter for the indicated conflicts and uses the point elsewhere. All rules stop at the first executed Submit or the end of the recorded replies. Without a submission the run fails. Invalid replies and misses perform no operation.

| Source | Traces | XY | Submit conflicts | Other conflicts | ID |
| --- | ---: | ---: | ---: | ---: | ---: |
| XY collection | 36 | 12 | 13 | 12 | 13 |
| ID collection | 36 | 10 | 11 | 14 | 21 |
| Total | 72 | 22 | 24 | 26 | 34 |

Twenty-two traces pass all four ways and 38 fail all four ways. Of the 12 remaining traces, two recover when we switch only Submit conflicts to ID and four when we switch only other conflicts. Six pass only when both groups use ID. This four-way contrast cannot identify which individual replies are necessary.

The gains come from seven transfers and five cap removals with the procedure supplied. All 24 unaided cap removals fail under all four rules. Both seed and menu change between 211 and 212. Each gives six gains. Three gains come from DeepSeek, four from GLM and five from Kimi. The other models show no change. Eleven gains occur in histories collected with ID. After the first different action the replies still refer to the original screens. The comparison cannot predict how an agent would respond to a new screen.

## DeepSeek transfer on seed 211

In robots-02, DeepSeek names Grip on turn 2 but points to Transfer. On turn 4 it names Transfer but points to Submit. Each link shows a new front-camera render at submission. We matched the commands, exceptions, simulation times and predicates to the original replay records.

| Rule | Turn | Observed state |
| --- | ---: | --- |
| [XY](../dist/research/transfer-02-xy.png) | 4 | The gripper travels empty. The controller rejects Lower before Grip. |
| [ID for Submit](../dist/research/transfer-02-stop.png) | 8 | The arm finishes empty. The tube remains in the left rack. |
| [ID for other conflicts](../dist/research/transfer-02-move.png) | 4 | The arm has lifted the tube but has yet to transfer it. |
| [ID](../dist/research/transfer-02-id.png) | 8 | The tube reaches the right rack and the check passes. |

## One turn at a time

We also switched a single reply to the alternative rule. A turn counts only when the change affects the executed sequence, excluding conflicts after an earlier Submit. Each denominator counts histories with at least one such opportunity.

- Among 35 histories with an editable turn, 34 fail under XY. Across 144 edits toward ID, a single change can rescue three histories (robots-10 turn 3, robots-34 turn 8 and procedure-11 turn 7).
- Thirteen of the 35 pass under ID. Across 154 edits toward XY, 12 of those 13 have at least one edit that breaks the pass.

The two directions have different denominators. Neither count estimates the probability of a random correction.

## Audit

Run `python3 scripts/verify_mismatch.py` with the Python standard library. It checks input hashes, decodes the grid, verifies all four schedules and both sets of edits, and recomputes subgroup counts. The earlier [dispatch](DISPATCH.md) and [offset](POINT_OFFSETS.md) records are reused only for the same history and the exact same sequence of turns and commands.

To repeat the new simulations with the original AutoBio environment, use `MUJOCO_GL=egl .venv/bin/python scripts/replay_mismatch.py /tmp/dispatch-replays/runs`. No API calls are needed. All 152 new schedules submitted. The log retains 27 AttributeError and 25 ValueError events. Thirteen schedules produced a gimbal lock warning across four histories. Omitting these histories leaves all 12 gains, three recoveries among 30 eligible failures and 12 losses among 13 eligible successes in the single-edit test.
