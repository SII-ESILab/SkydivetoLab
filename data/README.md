# Report data

Run `python3 data/verify.py` from the repository root. The script reads these files locally and does not call any model.

| File | What it measures |
| --- | --- |
| [Table 1](table1.csv) | Ten agents on four robot tasks and four software tasks, 200 trials |
| [Table 2](table2.csv) | Clicks and button labels on matched robot scenes, with and without written steps |
| [Table 3](table3.csv) | Successful submissions per instrument task |
| [Table 4](table4.csv) | Passes, failed submissions and trials ending without submission for each agent |

The main comparison has 200 trials. Each of ten agents encounters two scenes for each of four robot tasks and repeats each scientific software task three times. Nine model APIs use the same screen controller. Skydive controls the mouse through Freefall.

angle-guidance.json documents six additional diffraction trials with an explicit instruction to use the start-angle control. These trials are separate from the 200 main trials.

The four table CSVs give the reported values. instrument-runs.csv indexes the 120 instrument trials. archived-instruments.json lists the original 31 trials that come from results.json and screen-20261220/api-paired.json in the [project archive](../dist/research/). gpt-api.json contains 84 GPT API trials including the 24 additional robot comparisons. paired.json covers the 108 trials in Table 2, of which 36 also appear in Table 1. Its counterfactual field records the result of replaying the same replies with the other execution rule. desktop.json records the Skydive comparisons on the common panel. new-trials.json and additional-runs.json retain earlier non-GPT trials and interruptions. gemini.json contains the completed second diffraction trial. See the [project archive](../dist/research/) for original sources and the additional programmatic tests.

## Diffraction instruction

For the six additional trials, the task goal and the screen controller stayed the same. The controller appended the [start-angle instruction](../research/guidance/xrd-start-angle.txt) to the goal. Each trial allowed 40 requests and 180 seconds. Two Astra submissions passed all nine checks. Its remaining run reached the time limit. All three Qwen4-Max runs reached the request limit without submitting.

[Trial records](angle-guidance.json) include the requested actions, stop conditions and, for submitted runs, the simulator’s checks and saved scan settings. The 14 scripted pairs in the [diffraction controls](../docs/XRD_EXPORTS.md) test the checker separately.
