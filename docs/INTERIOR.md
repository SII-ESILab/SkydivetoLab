# Which rack transfers recover after sideways motion?

[Compare nine routes](https://haochengwang23.github.io/SkydivetoLab/results.html#interior) · [144 runs](../dist/research/interior-20261220.json) · [Outer slots](LIFT_SLOTS.md) · [Timing controls](LATE_LIFT.md)

On the outer slots, two rules made identical predictions for all 32 delayed lifts. Both missed the same pass. The intermediate slots let us test where the rules disagree. Each of eight new arm starts contributes nine pairs. Every pair uses the same Grip state for a direct lift and a second run where the controller moves sideways for 300 ms before lifting. These are scripted simulations with fixed actions. No model made new decisions.

## The paired outcomes

Immediate lifts pass 71/72 and delayed lifts pass 53/72. Both pass on 52 routes and never fail together. Delaying loses 19 passes and gains 1. The table gives passes at submission out of eight starts. Each cell shows direct / delayed counts.

| Start y | +164 mm | +200 mm | +236 mm |
|---|---:|---:|---:|
| −164 mm | 7 / 8 | 8 / 8 | 8 / 8 |
| −200 mm | 8 / 6 | 8 / 6 | 8 / 7 |
| −236 mm | 8 / 4 | 8 / 4 | 8 / 2 |

The native check requires horizontal error below 15 mm and tube height strictly between 829 and 831 mm. After one additional simulated second, all 144 outcomes were unchanged. All runs completed with no simulation warnings or clock resets.

### The one direct failure

- Seed 1807, -164 to +164 mm. Body height was 830.18 mm after release, 831.75 mm at submission and 833.10 mm one second later. The delayed run finished at 829.80 mm with 1.36 mm horizontal error.

## Testing the three rules

We chose each cutoff on the same eight 300 ms moves from seeds 1601–1608. Among midpoints between distinct consecutive training values, choose the smallest that maximizes correct predictions. Predict a pass below that cutoff. We fixed all three rules before running seeds 1801–1808. The training scores were 8/8, 8/8 and 7/8 respectively. The gap between the cap and body origins uses simulator state immediately before the lift. A screen agent cannot read that value. The other two rules use the planned source and target positions.

| Rule | Cutoff (mm) | TP | FN | FP | TN | Correct | Balanced accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3D gap | 6.7604365 | 47 | 6 | 1 | 18 | 65/72 | 91.71% |
| Absolute start y | 218.0 | 43 | 10 | 5 | 14 | 57/72 | 77.41% |
| Horizontal distance | 364.8879438344693 | 16 | 37 | 0 | 19 | 35/72 | 65.09% |
| Majority on test | — | 53 | 0 | 19 | 0 | 53/72 | 50.00% |

Positive means a pass. Balanced accuracy averages the fractions of actual passes and failures classified correctly. The majority row describes the test set. It uses outcomes and is excluded from the three frozen rules.

## Paired comparison by arm start

Scores count correct predictions out of nine delayed lifts. The two “only” columns count trials where one of Gap and Start was correct and the other was wrong. The final column follows three routes with the same displacement vector within each seed, in order −164 to +236, −200 to +200 and −236 to +164 mm. P and F mark pass and fail.

| Seed | x start → target (mm) | Gap | Start | Travel | Gap only | Start only | Matched routes |
|---|---:|---:|---:|---:|---:|---:|---|
| 1801 | 282 → 282 | 7 | 7 | 4 | 0 | 0 | P P F |
| 1802 | 318 → 318 | 8 | 8 | 5 | 0 | 0 | P P P |
| 1803 | 282 → 318 | 8 | 7 | 2 | 2 | 1 | P P P |
| 1804 | 318 → 282 | 9 | 6 | 7 | 3 | 0 | P F F |
| 1805 | 282 → 282 | 9 | 9 | 6 | 0 | 0 | P P F |
| 1806 | 318 → 318 | 9 | 9 | 6 | 0 | 0 | P P F |
| 1807 | 282 → 318 | 9 | 6 | 1 | 3 | 0 | P P P |
| 1808 | 318 → 282 | 6 | 5 | 4 | 2 | 1 | P F P |
| Total | | 65 | 57 | 35 | 10 | 2 | |

The gap rule wins on four starts and ties on four. All ten gains and both losses occur when the two x positions differ. We noticed that grouping after the runs.

We hold x fixed within each arm start and cycle four x pairs twice. Between-start comparisons also vary x. The nine routes reuse the same initial joints and controls. Treat the eight starts as repeated blocks. This study cannot identify a causal gap threshold.

## Reproduction

The first command checks the published data with the Python standard library. The remaining commands need AutoBio with MuJoCo 3.3.0. The simulations use a 64 MiB arena, 2 ms steps and a 500-step hold after submission. The checks recompute training cutoffs, per-start confusion matrices and paired differences, and verify matching states and timing.

    python3 scripts/verify_interior.py
    mkdir -p /tmp/interior/runs
    MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 scripts/replay_interior.py /tmp/interior
    python3 scripts/verify_interior.py /tmp/interior
