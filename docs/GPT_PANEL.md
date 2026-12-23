# Comparing clicks and button letters on the same robot panel

A model can name the right button and click somewhere else. In one transfer trial GPT-5.6 Terra asked to grip the tube. Its point landed on Submit, so the trial ended while the gripper was still open. The paired run followed the letters and moved the tube to the target rack.

| Requested configuration | Move tube by click | Move tube by letter | Remove cap by click | Remove cap by letter |
|---|---:|---:|---:|---:|
| GPT-5.6 Sol | 2/2 | 2/2 | 0/2 | 0/2 |
| GPT-5.6 Terra | 1/2 | 2/2 | 0/2 | 0/2 |

Each cell counts successes in two starting scenes. All 16 runs submitted a result. Each success required submission and a pass from the simulator. With only two scenes, one trial changes the fraction by half.

## What changed between runs?

The two controls had matching initial conditions, menu layouts and goals. Every reply provided a button letter and a point. The click control used the point, even if it missed every button. The letter control used the named button. Each run generated new replies as the scene changed. A trial allowed 14 decisions and 180 seconds. The first 16 trials gave the goal alone.

## What changed with written steps?

After reviewing those failures, we repeated the eight cap trials using the [same operating sequence](../dist/research/gpt-guided-20261220.json) as the six other models. It described the order of operations without naming any button letters or coordinates. The other settings stayed the same.

| Requested configuration | Remove cap by click with steps | Remove cap by letter with steps |
|---|---:|---:|
| GPT-5.6 Sol | 1/2 | 2/2 |
| GPT-5.6 Terra | 2/2 | 2/2 |

In the first scene, Sol named Open grippers but its click landed on Lift. Even after it issued the requested sequence, the simulator still reported failure. The paired run followed the letters and passed.

The [six earlier models](SCREEN_STUDIES.md) used the same panel. Sol and Terra used Codex with a fresh conversation for each trial, retained earlier turns and a required reply format. Sol and Terra are the requested configurations. The session did not return an independent model identifier. Skydive used a different client. These comparisons cover complete systems.

## Read a decision

In the [GPT records](../dist/research/gpt-panel-20261220.json), look for Terra, transfer, scene 211 and method point. The second reply named F (Grip tube) and returned the point (859, 397) on a scale from 0 to 1000. Multiplying by the last pixel on each axis and rounding gives (879, 254) on the 1024 × 640 image. That falls inside D (Submit), which spans x = 711–1007 and y = 238–295. The rejected and missed actions remain in the decision history. Only accepted actions appear under executed.

## Reproduce the results

Run these commands from the repository root with Python 3.

```sh
python3 scripts/verify_gpt_panel.py
python3 scripts/compare_systems.py
python3 scripts/compare_systems.py --json | diff - dist/research/task-comparison.json
```

The verifier checks the trial combinations, matching panels and simulator source identifiers, converts all 185 points from 24 trials to button hits and compares the dispatched actions with the recorded sequence. It checks the reported outcomes against the recorded simulator verdicts. It does not run inference or rerun the physics simulation.

The [task table](../dist/research/task-comparison.json) uses only the goal and click runs where the paired controls exist. An attempt that ran out of time or steps without submitting counts as a failure. Interrupted runs and failures to start have no score. The table excludes them from the denominator.
