# How long can the gripper recover from a premature transfer?

[Inspect the runs](https://haochengwang23.github.io/SkydivetoLab/results.html#recenter) · [Numeric checkpoints](../dist/research/return-window-20261220.json) · [Earlier matched routes](RECENTER.md)

One reply in the robot study named Lift while pointing to Transfer. We simulate the resulting sideways motion and interrupt it after 300, 350, 400 or 450 ms. A controller either lifts immediately, holds the last target, or moves back horizontally toward its position at grasp. The latter two take the same time before lifting. A held command can still move the gripper. Every condition then runs the same lift and placement procedure. The timing refers to simulated motion, independent of model inference.

The rack positions are (318, −200) and (282, 200) mm. Eight new arm starts (2101–2108) repeat across times. At each interruption the three branches match on positions, velocities, control targets and recorded diagnostics. We predicted a benefit of Return over Hold at 300 and 350 ms and less benefit by 450 ms.

## Paired results

| Motion before correction | Lift | Hold | Return | Return vs Hold, gains / losses | Return vs Lift, gains / losses |
|---:|---:|---:|---:|---:|---:|
| 300 ms | 2/8 | 0/8 | 8/8 | 8 / 0 | 6 / 0 |
| 350 ms | 0/8 | 1/8 | 8/8 | 7 / 0 | 8 / 0 |
| 400 ms | 0/8 | 0/8 | 4/8 | 4 / 0 | 4 / 0 |
| 450 ms | 0/8 | 0/8 | 4/8 | 4 / 0 | 4 / 0 |

At 300 ms, immediate Lift passes 2/8 on the new starts. On the earlier eight starts for this route it passed 0/8. The two groups share their route, not their initial arm positions. The original comparison stands. Of the 96 submissions, 0 change pass status after another second. The check requires a horizontal error below 15 mm and a tube body height strictly between 829 and 831 mm.

## Where failures occur

Each triplet gives medians in the order Lift / Hold / Return. The offset is the distance in the horizontal plane from the gripper's grasp position. We measure both distances immediately before lifting. The cap–body gap is an observation. The return command never reads it.

| Motion (ms) | Added Hold or Return (ms) | Gripper offset (mm) | Cap–body gap (mm) |
|---:|---:|---:|---:|
| 300 | 490 | 10.33 / 13.64 / 0.06 | 7.10 / 7.99 / 1.43 |
| 350 | 550 | 15.27 / 17.81 / 0.04 | 10.10 / 10.23 / 1.09 |
| 400 | 594 | 19.51 / 27.51 / 0.34 | 13.48 / 15.13 / 3.65 |
| 450 | 656 | 25.95 / 37.23 / 0.42 | 20.14 / 25.46 / 3.85 |

| Arm start | Return at 300 ms | 350 ms | 400 ms | 450 ms |
|---|---|---|---|---|
| 2101 | Pass | Pass | Fail | Fail |
| 2102 | Pass | Pass | Pass | Pass |
| 2103 | Pass | Pass | Fail | Fail |
| 2104 | Pass | Pass | Pass | Pass |
| 2105 | Pass | Pass | Fail | Fail |
| 2106 | Pass | Pass | Pass | Pass |
| 2107 | Pass | Pass | Pass | Pass |
| 2108 | Pass | Pass | Fail | Fail |

The same four starts pass at 400 and 450 ms. On all eight failed returns the gripper came within 1 mm of its horizontal grasp position before lifting. Both pads still touched the cap in each case. The earlier [gap rule](INTERIOR.md) predicts a pass below 6.7604365 mm. Applied immediately before the lift, it predicts success for 8 of these 8 failures. This is an exploratory check on a different intervention.

These interventions assume a controller knows when to interrupt the move. They measure recovery from a specified error in a simulator. A screen agent would still need to detect the error. The eight starts repeat, and the four times cannot establish a general deadline.

## Reproduction

The first command checks published data offline. To repeat the 96 scripted runs, use the [rack setup](RACK_ROWS.md) with MuJoCo 3.3.0 and a 64 MiB arena. The replay skips completed files when resumed. Each file holds one full run. The verifier checks resets, warnings, matched interruptions, equal-time controls and the score at submission and one second later.

    python3 scripts/verify_return_window.py
    out=$(mktemp -d)
    export MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python3 scripts/replay_return_window.py "$out"
    python3 scripts/verify_return_window.py "$out"
