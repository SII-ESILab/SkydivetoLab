# Does the arm need to move up, or just wait?

[Inspect the six trajectories](https://haochengwang23.github.io/SkydivetoLab/results.html#lift-height) · [All checkpoints and protocol](../dist/research/lift-height-20261220.json)

Deleting Lift from the [earlier transfer script](PAD_CONTACTS.md) removed a movement and some time. To separate these effects we let the gripper wait for as long as a standard 100 mm lift would take in each scene. The original AutoBio position check passed after every full lift and failed after every matched wait. The six conditions below are scripted simulator runs. No new model requests or changes to agent scores are involved.

## Matched interventions

We used twelve new seeds, 1401–1412. Each seed supplied six independent resets. The recorded positions, velocities, commands and target matched through Grip. First we measured the duration of the original Lift. For Wait we held the grip command unchanged for exactly that many simulator steps (694–715 steps of 2 ms). For zero we skipped the operation. Each shorter lift used the original orientation, planner and 20 interpolation intervals. After the intervention every script requested Transfer, Lower, Release, Withdraw and Submit. We cycled the order of the five remaining conditions across seeds. Only Wait and the full Lift match intervention duration.

| Requested movement | Both pads on cap | Cap near | Body near | Pass at submission | Flagged runs |
|---|---:|---:|---:|---:|---:|
| Wait | 8 | 8 | 0 | 0 | 1 |
| Skip | 7 | 7 | 0 | 0 | 3 |
| 25 mm | 12 | 12 | 0 | 0 | 0 |
| 50 mm | 12 | 12 | 0 | 0 | 2 |
| 75 mm | 12 | 12 | 12 | 12 | 0 |
| 100 mm | 12 | 12 | 12 | 12 | 0 |

Counts are out of 12. Contacts and proximity are recorded at the end of horizontal Transfer, before lowering. Near means horizontal error below 15 mm. The native check at submission requires body error below 15 mm and body height strictly between 829 and 831 mm. The cap is measured separately.

At 50 mm both pads still touched the cap in all scenes after Transfer. Body errors then ranged from 94 to 233 mm rounded to the nearest mm. With a 75 mm request all 12 passed after release. This interval identifies two tested settings with different results. It does not locate an exact cutoff. Interpolation duration varies with path length and the model of the tube can separate under load.

## Integrity checks and anomalous motion

During every simulator step we recorded any reversal of the simulation clock and the maximum distance between the body and cap origins so far. A reversal or distance above 1 m flags the run. Six runs crossed the distance limit. The first flagged operation was Transfer in 1401 Wait and 1406, 1410 and 1411 Skip, and Release in 1401 and 1411 at 50 mm. The clock reversed in 1401 Wait, 1410 Skip and 1411 at 50 mm. All reached submission. The extreme values are numerical failures and have no physical interpretation.

The primary counts keep every outcome. Removing an entire seed if any of its runs is flagged leaves 1402–1405, 1407–1409 and 1412. The full lift beats Wait in 8/8 retained pairs. Raising the request from 50 to 75 mm also changes failure to success in 8/8. The side views show the first fully unflagged seed. We replayed its six paths, checked every checkpoint and rendered a common side camera at the end of Transfer. These views illustrate the simulation and were never inputs to an agent.

## Reproduce

Run the audit from the repository root. It verifies the recorded origin and plan, common states, matched time, all action boundaries, anomaly counts and final position checks against the archived data.

```sh
python3 scripts/verify_lift_height.py
```

For fresh runs use the same AutoBio checkout as the [transfer study](DISPATCH.md) with MuJoCo 3.3.0. The output directory should be empty initially. Completed cells can be resumed. Compare the newly produced summaries to the released ones.

```sh
out=$(mktemp -d)
mkdir "$out/summary"
python3 -c 'import json,sys,pathlib; pathlib.Path(sys.argv[1]).write_text(json.load(open("dist/research/lift-height-20261220.json"))["design"])' "$out/design.txt"
MUJOCO_GL=egl python3 scripts/lift_height.py "$out/runs"
python3 scripts/verify_lift_height.py "$out"
```
