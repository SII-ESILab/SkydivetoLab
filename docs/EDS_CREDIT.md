# Which EDS clicks receive credit?

[Compare the controls](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-credit) or inspect the [paired evidence](../dist/research/eds-credit-20261220.json). Run `python3 scripts/verify_eds_credit.py` from the repository root. It joins six cohorts by submission digest and checks every pair.

## What counts as completion

The Area task requires the upstream checks for Label (S3), Maps (S5) and Elements (S6) plus [our local composite check](../dist/modules/instrument-audit.mjs) (A1). A1 requires a click on Composite, the map title and the composite image reference at submission. We also audit OpenComposite (S7), which has no role in the local grade.

We inspected all submitted Area runs in the main API comparison and five follow-up cohorts. Each record has a distinct digest and run identifier. The [event logger](../dist/modules/labos-frame.mjs) records trusted clicks and changes. Each record covers one document with no change events. No click targeted Si or mini-si. S3 and S5 matched clicks on Label and Maps in every submission. Eight submissions received S6 without a click on Elements of Interest. Five had both. A click is a proxy for operating the control, not a measurement of the final filter setting.

| Cohort | Submitted | S6 | Clicked Elements | A1 | Checks passed | With click criterion |
|---|---:|---:|---:|---:|---:|---:|
| [Main](../dist/research/eds-checks-20261220.json) | 3 | 3 | 0 | 0 | 6 | 3 |
| [Area](../dist/research/eds-area-20261220.json) | 6 | 1 | 0 | 0 | 3 | 2 |
| [History](../dist/research/eds-followup-20261220.json) | 7 | 2 | 0 | 0 | 6 | 4 |
| [Pacing](../dist/research/eds-followup-20261220.json) | 3 | 0 | 0 | 0 | 1 | 1 |
| [Step cues and controls](../dist/research/eds-control-20261220.json) | 8 | 5 | 5 | 4 | 23 | 23 |
| [Checklists](../dist/research/eds-index-20261220.json) | 6 | 2 | 0 | 0 | 10 | 8 |
| Sum | 33 | 13 | 5 | 4 | 49 | 41 |

The last column replaces only S6 with a logged Elements click. All four passes survive this sensitivity analysis. We retain all original scores. Runs without a submission are outside this comparison. The cohorts have different prompts, models and time budgets. Pooling their submissions does not estimate agent success.

## Six controlled pairs

In the pinned EDS frontend the event classifier checks the substring `si` in lowercased text before the Composite selector. For each of three locations we ran two fresh pairs, reversing order on the second pair. We inserted a zero-width space (U+200B) between the two letters in one text node in the second condition. The checker, target IDs and operating sequence stayed intact. Every pair matched on the full PNG digest immediately before the click, pointer coordinates, target ID, initial state and target text after removing the space. The first setup attempt stopped at a disabled Start button because the temporary bridge lacked its installation stamp. It produced no trial.

| Click | Text source | Original → split | What happened |
|---|---|---|---|
| Gap below Label | Panel includes COMPOSITE | S6 yes → no | Elements stayed off |
| Maps under the Label dialog | Dialog includes desired | S6 yes → no | The overlay intercepted the click |
| Composite after Elements | Button reads COMPOSITE | S7 no → yes | Both sides displayed the map and passed A1 |

All four agent submissions with a confirmed map also lacked S7. These pairs isolate the classifier behavior on the tested screens. Historical text was not captured with every click, so the eight discrepancies cannot each be attributed to a particular word.

To repeat the browser controls, install the local LabOSBench simulator using the repository instructions, start the bridge and make Playwright available to Node. Run `node scripts/eds_text_controls.cjs /tmp/eds-text-new 8767` with an empty output directory and the local bridge port. Set `CHROME_BIN` to use a system Chrome binary. Keep raw output local. The public verifier checks the recorded digests and outcomes without distributing simulator screenshots or contacting a model.
