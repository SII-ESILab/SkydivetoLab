# Does a step number keep an agent on track?

[Compare the three replays](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-repair) or run `python3 scripts/verify_eds_index.py` to verify the [deidentified actions and browser events](../dist/research/eds-index-20261220.json).

DeepSeek-V4.1-Flash-1214 completed three earlier Area runs with [one explicit instruction per turn](EDS_CONTROL.md). Here every turn includes the **entire** nine-item checklist. In one condition the prompt also appends the current turn number, starting at one and advancing after every reply even if a click misses. Neither condition includes previous actions. The comparison asks whether adding the number helps with the list already visible. The earlier cue study used a different prompt and is reported separately.

A script positions the workbench. Each call receives the 1280 × 900 view, task and instructions. The model clicks or waits. We allow 12 actions and 180 seconds to dispatch, waiting 8 seconds after the second action and 1.65 seconds elsewhere. A nine-action scripted run passed all four checks. Click locations and activations are recorded separately. The agent never sees these logs.

| Prompt | First deviation from the scripted path by block | Submissions | All checks | Calls | Tokens |
| --- | --- | ---: | ---: | ---: | ---: |
| List | 2, 3, 5 | 3/3 | 0/3 | 23 | 24,119 |
| List plus current turn | 6, 4, 4 | 3/3 | 0/3 | 27 | 28,485 |

The three pairs alternate which condition comes first, starting with the numbered one. In the second numbered run the local process stopped after two responses. Both were reused only after matching the exact prompts and image hashes on a fresh instance. The restored run had 166 seconds including those two actions. No request was repeated. Excluding this run still leaves no passes. All six submissions lack a composite map.

## What if one click had reached Close?

After inspecting the first numbered run we replayed the original nine clicks and then moved only the first missed Close to the center of the × button. We applied the same rule to the other two numbered runs. The original replays matched all input images and click events. The modified replays matched the images through the changed turn. Every later coordinate was held fixed even when the screen changed.

| Numbered run | Turn moved | Checks before and after | What happened next |
| --- | ---: | --- | --- |
| 1 | 6 | S3, S5 → S3, S5, S6, A1 | Moving (999, 434) to (833, 387) cleared the overlay. The next two points reached Elements and Composite. |
| 2 | 4 | S3, S6 → S3 | The next two clicks landed on panels. Maps never opened. |
| 3 | 4 | S3, S6 → S3, S5 | Maps opened but the next click hit the dialog title. |

The [S6 check](EDS_DIALOG.md) can credit a run without a real Elements activation. We use browser click events and the displayed output to distinguish those cases. These post hoc replays isolate the interface response to one changed point. They cannot tell us how a model would react to the changed screen and do not contribute scores.
