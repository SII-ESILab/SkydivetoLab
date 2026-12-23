# Can the model find Maps and finish an EDS Area map?

The [interactive results](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-context) separate three questions. All observations come from an instrument simulator. Use Python 3 from the repository root to check the archived responses and counts.

```sh
python3 scripts/verify_eds_dialog.py
```

## Can it click the next control?

We held six 1280 × 900 screens fixed. Each pair showed the same stage with a dialog open and then dismissed. The stages followed Point Label, Area Label and Area Maps. With a dialog open, the correct target was the close icon. After dismissal, it was Semi-quant, Maps or Elements of Interest respectively.

DeepSeek-V4.1-Flash-1214 and Qwen4-Max each saw all six screens twice per instruction in shuffled blocks. We compared a goal alone with the same goal plus a dialog reminder. No history was shown. Both instructions yielded 24/24 clicks inside the browser hit masks. We replayed all 48 clicks in the browser. One DeepSeek response labeled a correct close click as “other”, leaving 47/48 correct labels. With no click errors there is no measured benefit from the reminder. [Responses and row masks](../dist/research/eds-dialog-20261220.json)

## Does the full sequence work?

In an exploratory follow-up, a script opened the workbench and positioned the page with Submit in view. The model had up to 12 clicks or waits and 180 seconds to issue actions, with a 1.65 second delay after each action. A nine-click reference passed all four checks. We ran each model once per instruction. The shared note described both workflows and recommended Point first. The Area note described only this task.

| Checks at submission | Goal alone | Shared note | Area note |
| --- | ---: | ---: | ---: |
| DeepSeek | 0/4 | 2/4 | 0/4 |
| Qwen4-Max | 0/4 | 0/4 | 1/4 |

All six runs chose Area and submitted. None displayed the composite. The different starting view and action limits warrant reporting these six separately from the earlier benchmark. One run per cell gives little evidence about the relative merits of the notes.

## What changed on one failed screen?

On turn six of the Qwen4-Max Area-note run, the model chose disabled Elements one row below Maps. We kept that image and the procedure fixed. Four shuffled blocks crossed inclusion of the previous five actions with a cue explicitly naming Maps as the next objective. We excluded the original error.

| New clicks on Maps | Procedure alone | Procedure plus cue |
| --- | ---: | ---: |
| Five actions included | 0/4 | 4/4 |
| Actions omitted | 4/4 | 4/4 |

The four misses fell on the lower row. The graphic shows the predicted pixels on a schematic of the controls. The cue supplies the next step. The screen was selected after observing the error. These observations cannot establish whether suppressing history improves completion on fresh runs. [Runs and retest](../dist/research/eds-area-20261220.json)
