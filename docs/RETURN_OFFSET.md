# How precisely must the gripper return?

[Inspect the starts](https://haochengwang23.github.io/SkydivetoLab/results.html#return-offset) · [Checkpoints](../dist/research/return-offset-20261220.json) · [Earlier timing](RETURN_WINDOW.md) · [Extra grasp](REGRIP.md)

A 3 mm shortfall cost seven placements in each set of 16 matched comparisons. Aiming 3 mm past the grasp helped five times on the initial starts but never on the replication starts. Both pads touched the cap before lifting in all 96 simulations. Pad contact alone failed to distinguish successful returns.

## Controlled change

The arm moves sideways prematurely from (318, −200) toward (282, 200) mm. After 400 or 450 ms the controller plans a horizontal return to its position at grasp. We vary its endpoint along the measured direction of movement. Positive means short of the original grasp. Negative means past it. We scale the time argument of each trajectory to preserve the duration of the centered plan. The number of simulation steps before lifting is identical within each triple. Subsequent movements use the same skills but may take different times.

| Starts | Delay | 3 mm short | Center | 3 mm past | Short vs center, gains / losses | Past vs center, gains / losses |
|---|---:|---:|---:|---:|---:|---:|
| 2101–08 | 400 ms | 1/8 | 4/8 | 8/8 | 0 / 3 | 4 / 0 |
| 2101–08 | 450 ms | 0/8 | 4/8 | 5/8 | 0 / 4 | 1 / 0 |
| 2201–08 | 400 ms | 6/8 | 7/8 | 7/8 | 0 / 1 | 0 / 0 |
| 2201–08 | 450 ms | 1/8 | 7/8 | 6/8 | 0 / 6 | 0 / 1 |

The same eight starts recur at both delays in each set. At 400 ms the gains from going past come from 2101, 2103, 2105 and 2108. At 450 ms start 2101 gains again while 2205 loses. The effect of passing the grasp depends on initialization. We predicted more losses when stopping short than when moving past, and observed that ordering in all four rows.

The table describes commanded positions. Before lift the median measured projection ranged from +2.97 to +3.34 mm when short, +0.31 to +0.39 mm at center and −2.28 to −2.05 mm when past. The actual distances on the two sides are unequal. One second after submission, all outcomes remained unchanged.

## Replay

The first command checks the stored records offline. A full run requires the [local rack setup](RACK_ROWS.md) and MuJoCo 3.3.0. The public arrays use past, center, short in that order. Each centered run reproduces an earlier checkpoint sequence and is counted here as a matched control. The new data include 64 noncentral runs. No agent was queried.

    python3 scripts/verify_return_offset.py
    out=$(mktemp -d)
    export MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python3 scripts/replay_return_offset.py "$out"
    python3 scripts/verify_return_offset.py "$out"
