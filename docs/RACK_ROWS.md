# Does the row pairing change recovery?

[Inspect matched outcomes](https://haochengwang23.github.io/SkydivetoLab/results.html#rack-rows) · [New trials](../dist/research/rack-rows-20261220.json) · [Earlier placements](INTERIOR.md)

A tube is gripped inside a rack. The controller either lifts it immediately or starts moving sideways for 300 ms before lifting. We noticed that all 12 disagreements between our gap and starting-column rules occurred when the starting and finishing rows differed. In the earlier study, each arm start had a single row pairing. Here we vary both x positions within each start. These are scripted replays.

## Exploratory crossing

Eight starts (1801–1808) each have four row combinations, two column combinations and two timing conditions. We use 32 runs from the [intermediate-slot study](../dist/research/interior-20261220.json) and 96 new runs. Each count is out of eight. The same-row cases keep the full displacement vector fixed across the two row settings. Exchanging unequal rows reverses the sign of the 36 mm x component and preserves the length.

| y start → target (mm) | Before lift | x 282 → 282 | 318 → 318 | 282 → 318 | 318 → 282 |
|---|---|---:|---:|---:|---:|
| −164 → +164 | None | 8 | 8 | 7 | 8 |
| −164 → +164 | Move 300 ms | 8 | 8 | 8 | 7 |
| −200 → +200 | None | 8 | 8 | 8 | 8 |
| −200 → +200 | Move 300 ms | 8 | 8 | 8 | 2 |

On the short route, each timing succeeds on 31/32 placements. Both failures occur on seed 1807 but switch rows. On the middle route, switching only the source row changes six of 16 delayed outcomes. Switching only the target row also changes six of 16. Both comparisons involve the same six failures. All six occur on the 318 → 282 route. With the other row pairs all starts recover. Two extra camera repeats reproduce both short-route records on seed 1807 for 282 → 318 and are excluded from the counts.

## Independent replication

We selected the middle route and the unequal rows after the exploratory crossing. Before running seeds 1901–1908 we predicted more recoveries when moving from 282 to 318 than in the reverse pairing. Each new start contributes both row pairings and both timing conditions, giving 32 additional trials. The two routes change both endpoints. Direction alone cannot be isolated from endpoint position.

| x start → target (mm) | Immediate lift | After 300 ms | Cap–body gap before delayed lift |
|---|---:|---:|---:|
| 282 → 318 | 8/8 | 8/8 | 5.606–5.622 mm |
| 318 → 282 | 8/8 | 0/8 | 7.097–7.183 mm |

All eight delayed comparisons favor 282 → 318 and none favor the reverse. The earlier 6.7604365 mm gap cutoff classifies all 16 delayed outcomes correctly. Gap is a simulator diagnostic. Both row pairings have the same starting y and planned distance. All 160 observations across the two studies keep their score one second after submission. There were no aborts, clock resets or simulator warnings.

## Reproduction

The first command recomputes the paired tables and tests initial control and grip matches using the archived results. The replay requires AutoBio and MuJoCo 3.3.0 with a 64 MiB arena. It generates only the 128 new cases. The verification script reads the other 32 from the earlier study. The public comparison array provides the 96 unequal-row outcomes displayed on the site.

    python3 scripts/verify_rack_rows.py
    mkdir -p /tmp/rack-rows/runs
    MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 scripts/replay_rack_rows.py /tmp/rack-rows
    python3 scripts/verify_rack_rows.py /tmp/rack-rows
