# Can a lateral return rescue a transfer?

[Compare matched actions](https://haochengwang23.github.io/SkydivetoLab/results.html#recenter) · [80 new trials and paired outcomes](../dist/research/recenter-20261220.json) · [16 earlier interruptions](../dist/research/rack-rows-20261220.json)

A controller starts moving a tube sideways while it is still in the rack. We interrupt the move after 150 simulation steps (300 ms). From the same positions, velocities and controls, we compare three scripted responses.

* **Lift** starts the normal lift immediately at interruption.
* **Hold** keeps the last command for the duration of a planned return. The gripper can continue moving.
* **Return** drives the gripper back toward its horizontal coordinates at the end of grasp, preserving its current height and orientation as targets. The return uses five interpolation intervals and the usual controller settling time. It uses no tube or cap measurements.

All three then follow the same lift and transfer sequence. The pass check at submission requires tube position within 15 mm of the target in the horizontal plane and height strictly between 829 and 831 mm. The cap–body distance is a diagnostic in the simulation. It plays no role in choosing the return action.

## Passes at submission

The first two routes reuse 16 interruption states from [the row replication](RACK_ROWS.md), with two new actions per state. For the second route we predicted that Return would improve on Hold. On the first route we checked for lost successes. Both endpoints then shift together by 36 mm in either direction along y. We tested Return against Hold on each shifted route with eight fresh starts. Each row contains eight matched triples. All displacements along y are +400 mm.

| Arm starts | x (mm) | Starting y | Lift | Hold | Return | Return vs Lift, gains / losses | Return vs Hold, gains / losses |
|---|---|---:|---:|---:|---:|---:|---:|
| 1901–1908 | 282 → 318 | -200 | 8/8 | 2/8 | 8/8 | 0 / 0 | 6 / 0 |
| 1901–1908 | 318 → 282 | -200 | 0/8 | 0/8 | 8/8 | 8 / 0 | 8 / 0 |
| 2001–2008 | 318 → 282 | -164 | 8/8 | 1/8 | 8/8 | 0 / 0 | 7 / 0 |
| 2001–2008 | 318 → 282 | -236 | 3/8 | 0/8 | 8/8 | 5 / 0 | 8 / 0 |

All pass decisions agree one second later. The two rows within each phase share arm starts. Do not count them as independent draws. Return adds time compared with Lift. Only Hold matches its duration. The interventions test a fixed scripted error with a known interruption time. A screen agent would still need to detect that error.

## State just before lifting

Distances are medians in mm, ordered Lift / Hold / Return. Offset measures gripper displacement in the horizontal plane since grasp. The gap measures the three-dimensional distance between the cap and tube origins.

| Starting x | Starting y | Extra time for Hold or Return (ms) | Offset | Gap |
|---:|---:|---:|---|---|
| 282 | -200 | 490 | 8.52 / 10.84 / 0.04 | 5.61 / 6.80 / 1.71 |
| 318 | -200 | 490 | 10.33 / 13.64 / 0.08 | 7.11 / 8.01 / 1.49 |
| 318 | -164 | 490 | 9.38 / 12.50 / 0.04 | 6.42 / 7.27 / 1.57 |
| 318 | -236 | 484 | 11.12 / 13.74 / 0.07 | 7.59 / 8.30 / 1.27 |

## Reproduction

The offline verifier checks the exact state records through interruption, equal step counts for the two timed actions, controller resets, warnings, submissions and paired decisions. To regenerate the additional cases, use the AutoBio setup for the [rack study](RACK_ROWS.md) with MuJoCo 3.3.0 and a 64 MiB arena. Camera views on seed 2001 were for illustration only and are omitted from replay. Earlier immediate lifts are read directly from the row study.

    python3 scripts/verify_recenter.py
    out=$(mktemp -d)
    export MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python3 scripts/replay_recenter.py "$out/center" center
    python3 scripts/replay_recenter.py "$out/shift" shift
    python3 scripts/verify_recenter.py "$out/center" "$out/shift"
