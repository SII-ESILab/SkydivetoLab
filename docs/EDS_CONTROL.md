# Same screen, different next click

[Explore all nine runs](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-control) or run `python3 scripts/verify_eds_control.py` from the repository root. The [public record](../dist/research/eds-control-20261220.json) includes instructions, normalized actions, screen hashes, observed controls, click events, output checks and model usage.

## Design

We ran DeepSeek-V4.1-Flash-1214 in the EDS Area simulator. The script started and positioned the workbench. The model saw the current 1280 × 900 screenshot without earlier actions and could click or wait. It had 12 actions and 180 seconds to dispatch them. To allow the scan to finish we waited 8 seconds after the second action and 1.65 seconds elsewhere. Timing followed the turn number alone. Each block rotated the condition order. Every condition used the same written Area procedure.

- **Procedure** received only the shared task and Area instructions.
- **Visual rule** also received fixed instructions about recognizing the active view, dismissing dialogs and selecting enabled controls.
- **Step cue** also received the objective for the current turn. This explicitly supplies the solution order. The schedule advances even after a missed click. The model still locates the controls. No arm receives coordinates, browser events or a checker result as input.

## Observations

Eight runs clicked Area, Close, Label, Close, Maps and Close in order. Their seventh screenshots have the same SHA-256 digest. Five clicks selected Elements of Interest. Two landed on disabled Label. One submitted. The ninth run selected Point and submitted at turn five. This common-screen comparison is conditional on reaching it. The overall outcomes include every start.

| Condition | Activated Elements | Displayed composite | Passed all four checks |
| --- | ---: | ---: | ---: |
| Procedure | 1/3 | 1/3 | 1/3 |
| Visual rule | 1/3 | 0/3 | 0/3 |
| Step cue | 3/3 | 3/3 | 3/3 |

One visual-rule run activated Elements three times and submitted without the composite. All step-cued runs finished in nine actions. The successful procedure-only run dismissed the last dialog before submitting on turn ten. These are small development comparisons on one interface. The scheduled cues provide more information than the other conditions. We keep the earlier [history and timing pilots](INTERVENTIONS.md) and main scores separate.

## Verification

The nine runs used 83 replies and 83,608 reported tokens. The scripted reference passed in nine actions. After the fifth run submitted, capture of the final screenshot timed out. We retained its saved three-check result, verified all ten input frames and click events, then continued only the four unstarted runs. No model action was repeated for recovery. The public verifier uses recorded events for activations, since hovering over or clicking a disabled button does not activate it. A run without a submission has no partial checker score.
