# A point can earn full credit without a composition table

[Explore all six locations](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-point) · [36 submissions](../dist/research/eds-point-20261220.json) · [Check the pairs](../scripts/verify_eds_point.py)

Each run starts on a fresh EDS Point page. The script selects Point, presses on the micrograph, waits four seconds, clicks Label, closes the dialog, clicks Semi-Quant and submits. The instrument asks for a spectrum and a composition table. We compare its four interaction checks with the output of the last click.

| Sample | Full credit | Spectrum path | Table image decoded |
|---|---:|---:|---:|
| Left neighbor | 12/12 | 12/12 | 12/12 |
| Boundary center | 12/12 | 0/12 | 0/12 |
| Right neighbor | 12/12 | 12/12 | 12/12 |

The two flanks of each triple resolve to different tables. In the first triple the silicon row reads 24.37 wt% on the left and 20.38 wt% on the right. The center retains element labels without a spectrum curve. The simulator requests `semiquant_undefined.jpg`, which returns HTTP 404. A missing table does not mean zero silicon.

## What the checks see

The seven recognized colors in the simulator's phase map select different spectra. At the selected boundaries, rendering blends neighboring colors. The handler proceeds even when the sampled RGB value matches no lookup entry. The labels alone are insufficient evidence of a spectrum. We check for an SVG move command and the absence of an undefined value. For the table we separately attempt to decode the background image with the browser. This verifies that an image exists, without testing the chemistry.

All 36 sample presses target the micrograph. The page changes on mouse down. The subsequent click lands on BODY in every case. The checker records S2 on mouse down. S4 records the button click regardless of the resulting file. Historical model cells 26 and 32 have visible spectra but no recorded Semi-Quant click. We keep both at 3/4. The controlled failure here occurs later in the workflow.

## Selection and repetition

We rasterized the supplied phase map at 1816 × 1270 using the local Chromium canvas renderer and sampled its colors with the simulator's integer coordinate conversion. We considered horizontal triples spaced one CSS pixel apart. A candidate has an unrecognized center and two different recognized neighbors. We selected the nearest candidate by squared distance to each of six viewport anchors, with x in 540, 790, 1040 and y in 580, 780, breaking ties by y then x. The anchors refer to the screen before scrolling the canvas into view. Selection preceded the trials. No simulator code or image changed.

The initial micrograph PNG digest matches across all 36 runs. The second block reverses the first block's full order. Press coordinates, sampled colors, curve hashes, table references and scores repeat for every sample. This is a deliberately selected stress test. The 12 missing tables cannot estimate the frequency under natural clicks.

## Reproduce

Use the repository's pinned LabOSBench installation, its bridge, Playwright and Chrome at a 1280 × 900 viewport with device scale factor 1. Supply CHROME_BIN for a system Chrome executable. Browser rendering and scrolling can affect the sampled color. The script checks the independent sample color against the selected triple during extraction. Run from the repository root with the bridge already listening on 8767. The local script stores private screenshots and submissions. Only the derived checks, coordinates and hashes belong in the public data.

```sh
python3 scripts/verify_eds_point.py
out=$(mktemp -d)
node scripts/eds_point.cjs "$out" 8767 1
node scripts/eds_point.cjs "$out" 8767 2
python3 scripts/verify_eds_point.py "$out"
```

The verifier compares the public pairs directly. Record digests identify distinct submissions. Reproduction uses new run identifiers. No API key is needed.

## Does the one-pixel effect persist at other screen sizes?

[Counts and derived probe records](../dist/research/eds-viewport-20261220.json). We centered the Point micrograph in Chrome and enumerated integer CSS coordinates at least four pixels from each edge. We mapped the browser coordinates into the frame and sampled the phase image using the simulator's rounding order. Reversing viewport order reproduced the counts. The 17 × 17 hit-test grid checked that the canvas received pointer events.

| Viewport | Unmapped / eligible points | Different or missing table one step away / mapped interior |
|---|---:|---:|
| 1024 × 768 | 2,693 / 307,692 | 12,943 / 302,758 |
| 1280 × 900 | 3,400 / 375,585 | 14,391 / 369,709 |
| 1440 × 960 | 4,357 / 483,140 | 16,276 / 475,973 |

The second denominator only includes mapped points whose four cardinal neighbors are eligible. We count the center once even when different neighbors change and remove the table. These proportions describe the rendered image. Agents can concentrate on very different regions.

We checked two deliberately selected pairs at each size. One step changed table 6 to 13 in one pair and removed table 6 in the other. All 18 scripted submissions including controls received 4/4. Three visits returned to locations already selected as unmapped controls, leaving 15 distinct screen locations. Agent scores are unchanged.

To reproduce with the same local bridge, Chrome and display settings, run the following from the project root. The first command alone checks the published summaries. The last command adds the fresh counts and press events.

```sh
python3 scripts/verify_eds_viewport.py
out=$(mktemp -d)
node scripts/eds_viewport.cjs "$out/counts.json" 8767
node scripts/eds_point.cjs "$out" 8767 viewport
python3 scripts/verify_eds_viewport.py "$out/counts.json" "$out"
```
