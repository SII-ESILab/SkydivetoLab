# Does the SEM voltage check distinguish the exported images?

[Compare blocks](https://haochengwang23.github.io/SkydivetoLab/results.html#voltage) · [Histograms and checks](../dist/research/sem-voltage-20261220.json) · [Earlier chamber trials](SEM_CHAMBER.md)

The simulated task asks for 10 kV. In a separate chamber experiment both 15 kV trials passed. We ran 16 new scripted scans with the chamber closed, crossing four settings with four order blocks. Every run earned the voltage check S7 and all 11 checks. Every change to a higher label increased the mean gray level within the same block.

| Displayed kV | Score 11/11 | Mean gray | Block range | Difference from 10 kV | Black | White |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 4/4 | 8.99 | 8.987–9.000 | — | 9.16% | 0% |
| 15 | 4/4 | 18.52 | 18.500–18.535 | +9.52 | 7.49% | 0% |
| 20 | 4/4 | 75.86 | 75.807–75.894 | +66.87 | 6.05% | 0.92% |
| 30 | 4/4 | 94.11 | 94.023–94.168 | +85.11 | 5.96% | 3.69% |

Differences use unrounded paired means. Each PNG contributes all 1024 × 726 pixels converted with Pillow L. Black and white count exactly 0 and 255. The renderer adds noise. All 16 decoded RGB arrays differ, including repeated settings. The mean absolute difference per channel ranges from 0.21 to 2.03 for the 24 within-setting pairs. For the 24 different-setting pairs matched by block, the range is 9.50 to 85.17.

## Conditions

Each trial starts in a fresh browser context. Vent, open, wait for CLOSE, close and evacuate. Select WOOD, enable HT, set the voltage, set contrast and coarse focus at 65%, select Slow Scan 1, save and submit. The index, label, HT, sample and chamber state match at scan and save. The orders are 10/15/30/20, 15/20/10/30, 20/30/15/10 and 30/10/20/15. Each label occupies every position once.

LabOSBench revision 1ce7e1b uses slider indices 1 to 4 with internal brightness factors 0.1, 0.3, 1.5 and 1.9. The field named acc_voltage_kv stores those factors. We use the visible detent labels. The experiment characterizes this renderer and grader only. These scripted browser sessions add no agent scores.

## Reproduction

Run `python3 scripts/verify_sem_voltage.py` for the archived counts and histogram means. The public extract contains digests, histograms and sums of absolute differences. Computing the RGB sums again requires the local images. The following commands create new acquisitions with the [local bridge](SEM_CHAMBER.md) running on port 8767, Playwright and Chromium installed, plus Pillow and NumPy. Scan noise varies. Keep downloads and submission files private.

    out=$(mktemp -d)
    node scripts/sem_voltage.cjs "$out" 8767
    python3 scripts/extract_sem_voltage.py "$out"
    python3 scripts/verify_sem_voltage.py "$out/metrics.json"
