# When changing focus also changes the reference

[Interactive scores](https://haochengwang23.github.io/SkydivetoLab/results.html#sem-focus) · [Scan measurements](../dist/research/sem-focus-20261220.json) · [Reference comparison](../dist/research/sem-reference-20261220.json)

We expected stronger local contrast at the 65% coarse setting on the simulated WOOD sample. **All eight paired comparisons went the other way.** The 10% setting produced about twice the difference between neighboring pixels. Both settings received all 11 checks, including S9, and a separate quality score of 99.4/100 at the last focus event and at Save.

## What changes in the download?

We fixed the displayed voltage at the requested 10 kV, contrast at 65% of slider travel and the scan mode at Slow Scan 1. Percentages indicate click locations, not optical units. The two final coarse slider values were 175 and 27. A dash represents a 520 ms wait in place of the first adjustment. Every sequence occupied each order position once across blocks ABDC, BCAD, CDBA and DACB.

| Sequence | First | Final | Neighbor difference | Mean gray | S9 | Quality at Save |
|---|---:|---:|---:|---:|---:|---:|
| A | — | 65% | 0.3537 | 8.997 | 4/4 | 99.4 |
| B | — | 10% | 0.7464 | 9.035 | 4/4 | 99.4 |
| C | 10% | 65% | 0.3534 | 8.996 | 4/4 | 99.4 |
| D | 65% | 10% | 0.7469 | 9.032 | 4/4 | 99.4 |

We convert each downloaded 1024 × 726 PNG to Pillow L. Mean gray uses the whole file. For local contrast we trim 256 pixels on either side and 181 at top and bottom. In the central 512 × 364 crop we average the absolute differences of all horizontally or vertically adjacent pairs, weighting each edge equally. This statistic can also respond to noise. It cannot measure the resolving power of a microscope.

The mean difference in this statistic was −0.3926 for A minus B and −0.3935 for C minus D. Changing only the first adjustment changed the statistic by at most 0.0016 within any block. At corresponding pixels across complete images, mean absolute differences were 0.212–0.461 for 24 same-sequence pairs in different blocks, 0.212–0.460 for eight different histories ending at the same setting in a block, and 1.982–1.992 for 16 pairs ending at different settings in a block.

## What makes the scores tie?

The simulator applies the current display filter to both the acquired frame and the reference. It uses the larger of the two axis blur values for rasterization. A separate diagnostic took four additional frames before Save, in order 10%, 65%, 65%, 10%. Within each frame we held the raw image, reference, contrast, brightness and resize operation fixed. We used the original quality function for all six combinations. The native setting reproduced its logged score and all four component statistics each time.

| Image blur | Reference 2.57 px | Reference 5.71 px | Reference 0 px |
|---|---:|---:|---:|
| 2.57 px (10%) | 99.4 | 95.6 | 74.1 |
| 5.71 px (65%) | 88.5 | 99.4 | 69.8 |
| Difference | +10.9 | −3.8 | +4.3 |

These values repeated to the displayed precision in all four frames. Applying the same blur to both gives the two diagonal 99.4 values. With no added reference blur the scores differ by 4.3 points. Switching between the two nonzero fixed reference filters reverses the ordering. The reference choice therefore matters even for the same source pixels. The simulator also caps the PSNR contribution at 40 dB and sharpness ratio at one before rounding the total to one decimal. The zero-blur reference is a diagnostic choice. None of these scores establishes physical image quality.

## Reproduction

All runs used local browser controls. No model took part. One interrupted session in each experiment was retained separately and repeated from a fresh page. Only the 16 completed scans and four completed reference probes enter the tables. Reference probes each give six measurements of a single frame.

    python3 scripts/verify_sem_focus.py
    python3 scripts/verify_sem_reference.py

For a fresh run, use the same pinned LabOSBench setup as [the voltage study](SEM_VOLTAGE.md) with Playwright, Pillow and NumPy. Keep local outputs private. Set CHROME_BIN if using a system Chromium installation.

    out=$(mktemp -d)
    node scripts/sem_focus.cjs "$out/runs" 8767
    python3 scripts/extract_sem_focus.py "$out"
    python3 scripts/verify_sem_focus.py "$out/metrics.json"
    node scripts/sem_focus.cjs "$out/ref/runs" 8767 reference
    python3 scripts/verify_sem_reference.py "$out/ref"
