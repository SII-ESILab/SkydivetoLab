# When does an integer coordinate change a simulated measurement?

[Explore nine pairs](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-grid) · [Counts and controls](../dist/research/eds-grid-20261220.json) · [Earlier boundary study](EDS_POINT.md)

The six systems in the paired instrument trials issued 818 recorded clicks, including 126 on EDS Point. Both coordinates were integers in every case. The decoder accepts fractional coordinates, though the Gemini schema specified integers. To isolate the effect of this convention we start from exact target pixels. We cannot infer which pixels the agents intended.

For a coordinate x on an axis of length W, encode with `round(x * S / (W - 1))`, then decode with `round(code * (W - 1) / S)`. Both operations use nearest rounding with ties to even. The original instrument view uses 1280 × 900 and S = 1000. Additional sizes use the corresponding dimensions in the decoder. Each integer position at least four CSS pixels inside the micrograph counts once. We use the same browser phase lookup as the earlier study.

| View | Eligible | Moved | Initially mapped | Changed table | Lost table | Gained table |
|---|---:|---:|---:|---:|---:|---:|
| 1280 × 900 | 375585 | 81760 | 372185 | 443 | 699 | 644 |
| 1024 × 768 | 307692 | 6468 | 304999 | 48 | 49 | 48 |
| 1440 × 960 | 483140 | 147320 | 478783 | 587 | 1132 | 1038 |

At S = 1000 no position leaves the crop. The changed and lost counts use initially mapped targets. The gains use initially unmapped targets. The two types of damage together affect 0.31% of mapped positions at the original resolution. At S = 500 the same view loses or changes 4351 tables. At that scale 666 and 580 positions leave the crop at widths 1024 and 1440 respectively. The comparison excludes those positions from both numerator and denominator. At S = 2000 and 10000 every pixel returns to its initial location. S = 10000 is equivalent in precision to one decimal place on the original scale. A model still needs to locate the target.

## Checking actual files and scores

For each view we chose the moved site closest to the image center in each of three groups, breaking distance ties by row then column. The groups cover a different table, a lost table and an unchanged table. We applied both endpoints in new browser sessions, then repeated the 18 submissions in reverse order. Each pair differs by one horizontal pixel. All 36 submissions earned all four checks. Thirty produced a decodable table and the six planned loss endpoints produced none. The balanced controls illustrate the mechanism. Use the exhaustive counts above for image coverage. No model scores were changed.

At 1280 × 900 the press at (800, 495) moves to (799, 495). The simulator changes its silicon mass fraction from 20.38% to 24.37%. At (795, 480) the table shows 31.23% titanium. At (796, 480) there is no table. We check the availability of the simulator output, without evaluating chemical accuracy.

The robot interface has nine distinct rectangles across the archived layouts. At 1024 × 640 the round trip moves 23 columns. Exhaustive testing on each axis preserves membership in all nine rectangles. Consequently this mechanism cannot turn an exact on-button target into any of the 67 disagreements or 43 misses in 468 valid robot replies.

### Which errors could another decoder avoid?

Two intended pixels can produce exactly the same reported integer pair. In the 1280 × 900 view, there are 443 such pairs where the two valid pixels require different tables. A decoder given only the screen and those integers must be wrong for at least one member of each pair. This holds even if the decoder knows the simulated phase map.

We give each eligible pixel equal weight. For each pair of transmitted integers, we count the output tables among valid pixels encoding to that pair. If the largest count is *b* among *n* pixels, at least *n − b* answers must be wrong. Summing over disjoint groups gives the lowest possible number of errors. Choosing one representative pixel from a most frequent table in each group attains this bound. There are no observations about which location an agent intended.

| Screen width | Mapped pixels in scope | Reported pairs | Conflicting pairs | Errors under default decoding | Minimum errors |
|---:|---:|---:|---:|---:|---:|
| 1024 | 304,999 | 298,635 | 48 | 97 | 48 |
| 1280 | 372,185 | 291,876 | 443 | 1,142 | 443 |
| 1440 | 478,783 | 333,861 | 587 | 1,719 | 587 |

All three rows use the 0–1000 grid. Every conflicting pair has two valid pixels with distinct tables. The standard decoder gets one right. In these views every missing table in the mapped sample belongs to a group with a single valid table choice. Recovering those losses would require information about valid table locations. At 0–2000 the code uniquely identifies each in-scope pixel in all three views. These findings concern table identities in the simulator, independent of measurement accuracy.

The [grouped counts](../dist/research/eds-ambiguity-20261220.json) store the number of valid source pixels, the largest table count, the count the standard decoder gets right, the number of distinct tables and the frequency of each group type. Run `python3 scripts/verify_eds_ambiguity.py` to check the arithmetic against the earlier census. To recompute from a licensed render use `python3 scripts/count_eds_ambiguity.py /tmp/grid-render /tmp/grouped` after the rendering step below. The same interior and endpoint rules apply. No image assets are included.

## Replication

Run `python3 scripts/verify_eds_grid.py` from the repository root. It checks the archived replies, all rectangle boundaries, count consistency, click delivery, RGB lookup, curve presence, table decoding and repetition. The public summary alone cannot reconstruct the private phase map.

With the licensed local simulator bridge running on port 8767, use Playwright and Chrome at device scale 1. Set CHROME_BIN if needed. Counting uses NumPy and Pillow. Browser versions can change rasterization. Compare the regenerated counts and points before replaying the published sites. The final command re-extracts the derived record in a working copy. Keep raw images and submission files private.

```sh
node scripts/render_eds_grid.cjs /tmp/grid-render 8767
python3 scripts/count_eds_grid.py /tmp/grid-render /tmp/grid-data
node scripts/eds_grid.cjs /tmp/grid-controls 8767 1
node scripts/eds_grid.cjs /tmp/grid-controls 8767 2
python3 scripts/verify_eds_grid.py --extract /tmp/grid-controls /tmp/grid-data/counts.json /tmp/grid-data/points.json
```
