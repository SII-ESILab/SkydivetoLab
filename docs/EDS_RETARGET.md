# Can the same pixel display two different spectra?

[Try the comparison](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-history) · [Deidentified measurements](../dist/research/eds-retarget-20261220.json) · [Single-press neighbors](EDS_NEIGHBORS.md) · [Grid controls](EDS_GRID.md)

At 1280 × 900 the simulated EDS Point task reports no composition table at (900, 471) in a new session. After measuring (901, 471) and reopening the image, that same pixel displays the prior table with **20.38 wt% silicon**. Starting from (899, 471) instead leaves **24.56 wt%**. Both previous readings persist in the spectrum and element labels too. The simulator gives full credit in all three cases.

## Where the input lands

Each condition runs in a fresh document. We record the two trusted mouse presses, their targets and the colors sampled by the browser. We check the curve path, label digest, table name and image decode against isolated clicks. The second block runs in reverse order.

- Direct retry uses all six ordered pairs of the three nearby pixels. At both 100 ms and 4000 ms the second press lands on the map title in all 12 tests per delay. The initial reading persists. A second press at the same screen location no longer selects the specimen.
- Reopening completes the first readout, closes the dialog, clicks the backscattered electron image and selects the next point. Of 12 pairs, all eight mapped second points give their expected table. All four unmapped second points retain the first table.
- Replication uses disjoint points at three window sizes. Two known valid pixels and one unmapped pixel per size come from the grid controls. At each size the two valid points precede the blank, then each precedes the other. Each order is tested twice.
- Restoring the view repeats the initial centering scroll after reopening. Both conditions keep the original screen coordinates. We count the cases where the actual sample pixel changed, even when the resulting table happens to be correct.

| Window | Image shift after reopening (px) | Wrong pixel / 8 | Different class from requested pixel / 8 |
|---|---|---:|---:|
| 1024 × 768 | (+65, +49) | 8 | 6 |
| 1280 × 900 | (0, 0) | 0 | 0 |
| 1440 × 960 | (0, +10) | 8 | 6 |

The class column compares the two sampled colors before considering what the interface displays. After centering, all 24 second presses reach the requested pixel. All 12 mapped destinations give the new reading. All 12 unmapped destinations keep the old one. Thus removing the scroll offset exposes a separate problem with stale results. An empty entry in the simulator's color lookup leaves the previous spectrum variables in place. These observations concern this particular simulator and its scoring rule.

## Reproduction

The first command checks all four cohorts offline. Further commands use the local simulator and Chrome setup in [Grid controls](EDS_GRID.md). Use a working copy for extraction and keep captures local. The restore group reuses the replication sites.

    python3 scripts/verify_eds_retarget.py
    out=$(mktemp -d)
    python3 scripts/verify_eds_retarget.py --design "$out"
    for study in direct reopen replicate restore; do
        for block in 1 2; do
            node scripts/eds_retarget.cjs "$out/$study/runs" 8767 "$block" "$out/$study/points.json" "$study"
        done
    done
    python3 scripts/verify_eds_retarget.py --extract "$out/direct" "$out/reopen" "$out/replicate" "$out/restore"

Two attempts timed out during submission with no stored result. We reran those same cases. After interruptions, the runner resumed at missing outputs and kept all completed submissions. The 84 scored submissions are 24 direct, 12 reopened, 24 replication and 24 restored. The check compares actual canvas positions with isolated controls. At width 1440 the canvas moved inside the frame, so the frame coordinates alone did not reveal the shift.
