# Does a better next click carry over to a complete run?

The [interactive menus](https://haochengwang23.github.io/SkydivetoLab/results.html#button-swap) show three fresh responses to each robot image. The [EDS follow-up](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-context) tracks new workflows. Run `python3 scripts/verify_interventions.py` in this repository to recompute the contrasts from the two extracts.

## Move a button while keeping its letter

In the [earlier experiment](COORDINATE_UNITS.md), shuffling the menu changed several things together. Here we start from menu 211 and cross three factors independently for four named operations.

- Switch between camera crops from simulated scenes 211 and 212.
- Exchange the target with the button occupying its position from menu 212. The entire button moves, including its letter, so the display can be out of alphabetical order. The exchange moves one other button too.
- Rotate all remaining buttons by two positions, leaving those two rows alone.

For each combination, DeepSeek-V4.1-Flash-1214 saw the 1024 × 640 image once per shuffled block, three blocks in total. We supplied the operation, requested a letter and normalized point, and scored hits on that operation. We reuse no earlier replies. [All 96 responses](../dist/research/button-swap-20261220.json) give the correct letter. Of the 71 hits, 37 use the base row and 34 use the exchanged row. No moved-target prediction lands in the target's original row. These are screen decisions, with no robot action executed.

| Operation | Original row (hits) | Exchanged row (hits) |
| --- | ---: | ---: |
| Lift tube | 8 (8/12) | 3 (9/12) |
| Release tube | 2 (5/12) | 9 (12/12) |
| Support tube | 1 (12/12) | 7 (7/12) |
| Unscrew cap | 2 (12/12) | 8 (6/12) |

A disagreement means exactly one point hits. For repeats, 32 screens give three unordered pairs each. For one changed factor, 16 screen pairs give nine combinations each. Responses enter multiple pairs, so these rates are descriptive. Repeat disagreement is 30/96 (31.25%). Switching cameras gives 45/144 (31.25%), rotating other rows 47/144 (32.64%) and exchanging the target 71/144 (49.31%). These results cover four operations and two scenes.

## Start each EDS Area workflow from scratch

We followed up the [selected failure](EDS_DIALOG.md) with eight fresh runs using the Area procedure. Each model saw both conditions twice, with order reversed in block two. Both prompts started with an empty action list. From turn two we either appended the ordered actions or omitted the suffix. No explicit next-step cue was added. Browser events were collected separately for analysis. The model saw only screenshots and instructions.

All eight selected Area and dismissed the dialog. On turn three DeepSeek waited in all four runs and Qwen4-Max submitted in all four. DeepSeek opened Maps on both runs without history and neither run with it. One run without history reached 12 actions without submission. No composite appeared in any run. The scripted control completed all four checks in nine actions.

## Change the timing of the third observation

Four additional Qwen4-Max runs retained full history and omitted the sentence specifying the fixed pause in both arms. Only the delay after action two differed. The second block reversed the order of the first. We recorded whether Label was enabled and accessible at capture without using its state to choose when to capture.

| Pause | Label available | Label clicked at turn 3 | Submit at turn 3 | Complete |
| --- | ---: | ---: | ---: | ---: |
| 1.65 s | 0/2 | 0/2 | 1/2 | 0/2 |
| 8 s | 2/2 | 0/2 | 0/2 | 0/2 |

Both longer waits led to a click on disabled Maps. One run continued pointing to Maps until the turn limit. The shorter waits led to different actions. Removing the timing sentence also changes the prompt relative to the preceding eight runs. Compare delays within this four-run pilot only.

[All 12 runs](../dist/research/eds-followup-20261220.json) used the same simulated 1280 × 900 workbench, 12 actions, 180 seconds to dispatch and a 1.65 s pause outside the timing intervention. The browser target under the pointer can be disabled. Only recorded click events count as activation. No submission means no checker score and a failed completion. A spurious S6 credit remains possible, so we also report the composite directly. All follow-ups remain separate from the original benchmark.
