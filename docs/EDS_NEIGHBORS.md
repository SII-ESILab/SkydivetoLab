# Can a second click recover a missing spectrum?

[Inspect counts by window size](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-neighbors) · [Joint counts and browser checks](../dist/research/eds-neighbors-20261220.json) · [Original grid census](EDS_GRID.md)

At 1280 × 900 the simulated EDS point task maps 372,185 eligible pixels to tables before rounding. Of those, 699 lose their table when sent through a 0–1000 integer grid. Searching nearby can fill almost every blank while silently changing the material being measured.

| Width | Lost | Right first, original | Different | Blank | Both agree, original | Different | Withheld |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1024 | 49 | 24 | 25 | 0 | 1 | 0 | 48 |
| 1280 | 699 | 387 | 306 | 6 | 11 | 5 | 683 |
| 1440 | 1,132 | 640 | 487 | 5 | 15 | 2 | 1,115 |

Each eligible pixel counts once. We restrict the comparison to losses. Right first means add one to the transmitted horizontal code and keep the first returned table. If blank, try one code to the left of the original. Keep the transmitted vertical code fixed. Out-of-range positions count as blank. Agreement requires both neighboring codes to yield the same nonempty class. We use the intended class only for scoring. The histogram contains original, left, right and count in that order, with zero for blank. These frequencies describe this simulated raster. Model behavior and real specimen frequencies could differ.

## Paired browser check

We selected the nearest example to the image center for each type of nonempty agreement at width 1280. Each coordinate was tested in a separate fresh session. The second block reversed the order. All 16 submissions passed all four checks, including four with no curve or table. Start images matched across runs. The replay checks include the delivered click, table identity, spectrum, labels and submission.

| Target | Original table | Rounded | Left | Right |
|---|---|---|---|---|
| (901, 471) | 13 | (900, 471) blank | (899, 471) table 9 | (902, 471) table 9 |
| (901, 470) | 9 | (900, 470) blank | (899, 470) table 9 | (902, 470) table 9 |

The silicon entries in the rendered tables are 20.38 wt% for table 13 and 24.56 wt% for table 9. Each target gives the same retry outputs, but only one retains its original table. These two examples were selected to illustrate the contrast. The census supplies the frequencies.

## Reproduction

The first command audits the public record. For a new extraction use the [local bridge and renderer](EDS_GRID.md) in a working copy. Keep raw captures private.

    python3 scripts/verify_eds_neighbors.py
    out=$(mktemp -d)
    node scripts/render_eds_grid.cjs "$out/render" 8767
    python3 scripts/count_eds_neighbors.py "$out/render" "$out"
    node scripts/eds_grid.cjs "$out/runs" 8767 1 "$out/points.json"
    node scripts/eds_grid.cjs "$out/runs" 8767 2 "$out/points.json"
    python3 scripts/verify_eds_neighbors.py --extract "$out"
