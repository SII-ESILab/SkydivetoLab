# When does a second press open the EDS Point table?

[Try all four endings](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-retry) · [Inspect the 16 replays](../dist/research/eds-retry-20261220.json) · [Original attempts](../dist/research/screen-20261220/api-paired.json)

Two original submissions passed S1–S3 but missed the final Semi-Quant check. The screens showed two different labeled spectra. Qwen4-Max (cell 26, turn 21) pressed the button before Label enabled it. GLM-5.4 (cell 32, turn 28) pressed over it with a dialog still open. Both closed the dialog and neither pressed the button again. Neither received a table. Their scores stay at 3/4.

## Reconstructing the last screen

We selected Point and pressed the recorded sample position. We repeated the relevant button presses from the archive in order, omitting unrelated earlier actions. In cell 26 the earlier press produced a pointer-down event on a disabled button with no click. In cell 32 the overlay took the click. After Close, Semi-Quant was enabled in both cases. Only the script received the earlier coordinates for a retry.

| Screen | Sample in frame | Prior press in frame | Prior press on archived screen | Press on replay screen |
|---|---:|---:|---:|---:|
| Qwen4-Max | 607, 303 | 112, 173 | 145, 302 | 145, 302 |
| GLM-5.4 | 731, 386 | 108, 110 | 141, 430 | 141, 425 |

We mapped the original 0–1000 coordinates to 1280 × 900 screen pixels and preserved positions relative to the instrument. The local page placed the GLM frame five pixels higher. We moved all of its presses by that same amount. The archived screen after Close is the input to turn 24 or 30, before any further scrolling. For both cells the 446 × 242 labeled spectrum crop matched that screen pixel for pixel in all replays. The control outlines matched. Font rendering differed. Within each cell, all eight post-Close instrument images shared one digest. The extracts include these digests. Raw screens are private.

## Endings

We ran both cells under four conditions on fresh pages in one block, then repeated in reverse order. A successful retry requires full credit and a decoded table. We scrolled by 88 CSS pixels, moving the instrument down in the first case and up in the second. The translated press used the observed displacement of the button.

| After Close | Full credit | Tables loaded | What happened |
|---|---:|---:|---|
| Submit without another press | 0/4 | 0/4 | No table displayed |
| Retry without scrolling | 4/4 | 4/4 | Semi-Quant received the click |
| Scroll and keep the old screen point | 0/4 | 0/4 | Gap in cell 26, disabled Elements in cell 32 |
| Scroll and translate the point | 4/4 | 4/4 | Semi-Quant received the click |

The outputs were table images 7 and 13, each 1652 × 678 pixels. The test checks whether an image opened. It does not grade the chemical analysis. The two blocks repeat the same two states, so these counts cannot estimate how often an agent would retry or choose a useful location unaided.

## Reproduction

Run the first command offline to verify all original turn coordinates, pointer targets, displacements, checks, table identifiers and dimensions. Regeneration additionally needs the pinned simulator bridge listening on 8767, Playwright with headed Chrome on a dedicated 1280 × 900 display and Pillow for image digests. Run the commands from the repository root. Keep the script's page and scrollbar geometry fixed.

```sh
python3 scripts/verify_eds_retry.py
out=$(mktemp -d)
export CHROME_BIN=/usr/bin/google-chrome
node scripts/eds_retry.cjs "$out" 8767 1
node scripts/eds_retry.cjs "$out" 8767 2
python3 scripts/verify_eds_retry.py "$out" "$out.json"
```

Two unscored development checks preceded the study. The first moved two inner scroll containers at once and missed Label on the GLM page. Moving only the instrument body aligned its controls. The launcher exited between blocks, so we restarted the second block on a fresh display. An earlier, unlabeled spectrum crop differed by 30 of 107,932 pixels in one replay. All labeled spectrum comparisons at the actual branch matched. No scored submission was dropped.
