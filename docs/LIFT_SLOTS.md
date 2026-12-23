# Equal displacement, different transfer outcomes

[Compare the paired placements](https://haochengwang23.github.io/SkydivetoLab/results.html#lift-slots) · [64 runs](../dist/research/lift-slots-20261220.json) · [Timing experiment](LATE_LIFT.md)

After a gripped tube starts moving sideways inside its rack, can the arm still lift it and deliver it to a second rack? In the earlier eight scenes, correcting the movement after 300 ms succeeded four times. We held the delay fixed and moved both endpoints together to test whether the required displacement explains the difference.

## Matched placements

We use eight new arm initializations, seeds 1701–1708. Each has four combinations of source and destination columns. The source and target x positions cycle through (282, 282), (318, 318), (282, 318) and (318, 282) mm twice. Initial joints and controls match within each seed. Grip states match for each source before changing the destination. Each placement has a fresh direct transfer and a fresh correction run. Only the latter starts the horizontal move for 150 steps of 2 ms each before lifting 100 mm and replanning. Cell order rotates by seed. The simulator uses a 64 MiB arena throughout.

| Source y in mm | Target y in mm | Change in y | Direct | Correct after 300 ms |
|---:|---:|---:|---:|---:|
| −128 | +128 | 256 | 8/8 | 8/8 |
| −128 | +272 | 400 | 8/8 | 8/8 |
| −272 | +128 | 400 | 8/8 | 1/8 |
| −272 | +272 | 544 | 8/8 | 0/8 |

The two central rows have exactly the same displacement vector within each seed. Moving both endpoints by −144 mm along y changes seven results from pass to fail. Both pass on seed 1707. In the shortest and longest arrangements, all eight pairs pass only on the short route. All 32 direct controls pass. Every score persists one second after submission. No trial aborts, reversals or simulation warnings occur. These are repeated placements on eight arm starts, with no new model requests.

In the first matched pair, seed 1701, the tube finishes at 829.80 mm versus 875.23 mm. Both direct lifts finish at 829.80 mm. The native check requires height strictly between 829 and 831 mm and horizontal error under 15 mm. Four additional camera replays on this seed reproduce the full corresponding numeric records. Only derived measurements are published.

## Does cap separation help predict recovery?

In the earlier eight 300 ms corrections, the largest gap among passes was 6.569138 mm. The smallest gap among failures was 6.951735 mm. Before running these new cases we fixed the midpoint of 6.7604365 mm as the cutoff. We predict a pass for a smaller 3D distance between cap and body origins at interruption. The value comes from simulator state, which is unavailable to the screen agent.

| Predicted | Actual pass | Actual fail |
|---|---:|---:|
| Pass | 16 | 0 |
| Fail | 1 | 15 |

Accuracy is 31/32 (96.88%). Balanced accuracy is 97.06%. Always predicting the majority outcome, pass, gives 17/32 and 50% respectively. The only error is seed 1707 on the −272 to +128 route, with a gap of 6.964561 mm. The other seven seeds have no errors.

A simpler rule gives identical predictions on all 32 trials. It predicts success for the nearer source column. We examined this comparison after seeing new results. The midpoint between the two source groups in the original eight cases is 218 mm in absolute y. With only two extreme source positions here, these results cannot distinguish that rule from the gap rule. The cutoff is an exploratory predictor for a simulator.

## Verification

Run the first command below from the repository root to verify the archived records using the Python standard library. Replaying requires the AutoBio setup and MuJoCo 3.3.0. Create a fresh run directory, replay the conditions and verify those local records against the same design.

```sh
python3 scripts/verify_lift_slots.py
mkdir -p /tmp/lift-slots/runs
MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 scripts/replay_lift_slots.py /tmp/lift-slots
python3 scripts/verify_lift_slots.py /tmp/lift-slots
```
