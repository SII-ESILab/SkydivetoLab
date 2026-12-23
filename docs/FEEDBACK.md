# Can a model correct its own point?

[Inspect each live call](https://haochengwang23.github.io/SkydivetoLab/results.html#feedback) and [download the measured fields](../dist/research/feedback-20261220.json). From the repository root, run `python3 scripts/verify_feedback.py` with the standard library. The verifier checks selection, prompt hashes, points, the retry rule, terminal outcomes and token counts. It uses the earlier [transfer](../dist/research/screen-20261220/api-robots.json) and [cap](../dist/research/screen-20261220/api-procedure.json) records. It does not contact a model.

## One response per fixed screen and condition

We selected every DeepSeek-V4.1-Flash-1214 response where the letter and the decoded point disagreed in guided cap removal or baseline rack transfer. We used the named button as the target, irrespective of whether the operation suited the task. The grid runs from 0 to 1000 on both axes. The verifier maps a point to the nearest pixel on the 1024 × 640 panel and tests the inclusive button rectangle. Each request starts with an unchanged image and the target letter and operation.

* **Fresh** gives no previous point.
* **Miss** supplies the previous coordinates and says they missed.
* **Location** adds the button those coordinates hit, or says they missed all buttons. The prompt gives no correct coordinates.

The cap study shuffled frames and cycled over six condition orders. The transfer follow-up alternated the two retry orders. A point counts only if the answer parses as plain JSON with a valid letter and grid pair. Gain and loss compare Location to Miss on the same frame and target.

| Selected turns | Fresh | Miss | Location | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Cap with procedure | 7/16 | 4/16 | 14/16 | 10 | 0 |
| Rack transfer | — | 8/19 | 14/19 | 7 | 1 |
| Rack transfer, first turn per distinct image | — | 7/18 | 14/18 | 7 | 0 |

The last row uses the same calls. Cell 26 turns 12 and 13 share an image but request H and G respectively. We retained the first in this sensitivity check. Two transfer responses to Miss had Markdown wrappers. Both still point at the wrong button after unwrapping.

## Independent requests on the same subset

We sampled three distinct frames per task and seed, 12 in all. We ordered frame hashes, took the first frame under each original execution rule, then the first remaining frame. Each model got the same two prompts per frame. The historical point came from DeepSeek in every case. We alternated which prompt appeared first for each model and shuffled model order per image. The models had their original decoding settings. This subset was chosen for earlier DeepSeek misses and cannot serve as a general model ranking.

| Model | Strict Miss | Strict Location | Gained | Lost | Unwrapped Miss | Unwrapped Location |
|---|---:|---:|---:|---:|---:|---:|
| DeepSeek-V4.1-Flash-1214 | 4 | 7 | 5 | 2 | 5 | 7 |
| GLM-5.4 | 8 | 9 | 2 | 1 | 8 | 9 |
| Qwen4-Max | 10 | 9 | 2 | 3 | 12 | 12 |

All counts are out of 12. The two right columns accept one Markdown code block around JSON, using the same replies. Of 24 Qwen replies, five used the wrapper and all 24 points hit. On exactly these screens DeepSeek initially went from 3 to 11 strict hits. Repeating the same prompts produced a smaller difference. We kept both rounds.

## What happened when the controller waited for agreement?

DeepSeek chose its own operations on new simulated scene 214. We used menus 211 and 212 with reversed prompt order. If the letter and point disagreed, the robot did nothing. The next request, when available, asked for the original button on the identical image. A valid correction had to name and hit that button. Each decision and retry consumed one of 14 calls under the original 180-second limit. The robot parser accepts fenced JSON in both conditions. No score was shown.

| Menu | Feedback | Corrected / retried | Calls | Final body check | Submitted |
|---|---|---:|---:|---|---|
| 211 | Miss | 2/6 | 14 | Fail | No |
| 211 | Location | 2/4 | 14 | Pass | No |
| 212 | Location | 4/4 | 12 | Pass | Yes |
| 212 | Miss | 1/4 | 14 | Pass | No |

On menu 212, both runs named E (Withdraw) and pointed to D (Grip) at call 10. At call 11 the Miss reply landed in the gap and the Location reply hit E. The latter run submitted at call 12. On menu 211 the Location run reached the goal, released and withdrew. Its last five calls named Submit but missed it. A position check alone would count three successes. Requiring submission yields one. Two menu pairs on one scene cannot establish a completion benefit.

The fixed-screen studies used 158 requests (102,280 tokens). The four live runs used 54 requests (31,310 tokens). All calls returned. A separate MuJoCo replay of the recorded actions matched simulator time and the task predicate for all 54 calls. The public records omit raw images, response text and account details. The fixed-screen scores and live pilot are separate from the original agent results.
