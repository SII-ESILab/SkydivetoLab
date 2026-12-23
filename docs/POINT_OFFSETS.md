# How often does a pointing error change a robot result?

[Move the clicks](https://haochengwang23.github.io/SkydivetoLab/results.html#dispatch) · [Offset data](../dist/research/point-offsets-20261220.json) · [Baseline replay](DISPATCH.md)

For each of 72 recorded traces, we decode all valid points to a 1024 × 640 screen, even when the original run used the letter. We then add one fixed pair of integer offsets to every point in the trace. Both axes range from −8 to 8 pixels. Positive y points down. Button edges count. We leave misses and invalid replies idle, preserve controller errors and stop on Submit or the last response. The agent never sees a changed screen. This tests sensitivity of recorded actions, with no new model calls.

We count a trace once if **any** shift within the square changes its sequence of dispatched turns and skills or its submitted result. The slider instead shows one chosen shift from the center column. Every horizontal position in each row produced the same schedule on this panel.

| Maximum shift per axis | Sequence changes / 72 | Passes lost / 22 | Passes gained / 50 | Always pass |
|---:|---:|---:|---:|---:|
| 1 | 14 | 0 | 0 | 22 |
| 2 | 18 | 0 | 0 | 22 |
| 4 | 25 | 1 | 0 | 21 |
| 8 | 28 | 1 | 0 | 21 |

At radius eight, sequences change in 10/24 transfers, 10/24 cap removals and 8/24 cap removals with the procedure. They change in 12/36 traces originally driven by points and 16/36 driven by letters, or 15/36 on seed 211 and 13/36 on seed 212. The only lost pass comes from a transfer originally driven by points on seed 211. No gains occur in any group.

In DeepSeek transfer cell 03 the lift on turn 3 lands at y = 556 in [502,559]. Moving down four pixels misses it. Transfer on turn 4 lands at y = 307 in [304,361]. Moving up four misses that button. Only shifts from −3 through +3 pass. The shift applies to the whole trajectory, so other clicks can also change.

## Holding the requested operation fixed

The two historical seeds change both scene and menu. We separately reuse the [crossed screen probes](COORDINATE_UNITS.md). For each of 112 grid answers we measure signed distance to the closest edge of the target. A hit survives every offset in a square of radius k if that distance is at least k. A missing answer cannot hit. These are button hits on static images.

| DeepSeek scene | Menu | Original hits / 20 | Survive eight pixels / 20 |
|---|---|---:|---:|
| 211 | 211 | 13 | 12 |
| 211 | 212 | 10 | 9 |
| 212 | 211 | 17 | 17 |
| 212 | 212 | 10 | 9 |

The 80 responses include repeated draws. The menu difference survives in both scenes. The other 32 responses comprise 16 each from GLM (2 hits, 1 survives) and Qwen4-Max (15 hits, all survive). On the separate 12 matched retry screens, Qwen4-Max retains all 24 hits across both prompts if code fences are accepted. The data also include the initial DeepSeek draws separately from the common repeat panel. Small groups and shared images limit generalization.

## Reproduction

Run from the project root. The first command checks the released events and reconstructs each offset assignment without simulation. The rest use the same local AutoBio install as the baseline. We share a schedule only within a trace and only on an exact match of turns and skills. There are 167 distinct schedules across traces, of which 83 matched earlier simulations and 84 required fresh runs. All have outcomes. MuJoCo logged nine gimbal lock warnings. An interrupted worker resumed from saved runs.

```sh
python3 scripts/verify_point_offsets.py
out=$(mktemp -d)
MUJOCO_GL=egl python3 scripts/replay_point_offsets.py "$out"
python3 scripts/verify_point_offsets.py "$out" "$out.json"
```

In each trace, ids indexes outcomes at (dy + 8) × 17 + dx + 8. Schedule zero is unshifted. The 289 settings per trace are deterministic comparisons on the same replies.

## What if only one turn is wrong?

We moved just one click anywhere within eight pixels per axis, exhaustively enumerating distinct changes to the dispatched turns and skills. Across the same 72 records, 123 alternatives changed the action sequence in 28 traces. Only two alternatives changed the final decision. Both lost DeepSeek's original transfer in cell 03. One removed Lift on turn 3, the other removed Transfer on turn 4. No single such edit rescued a failure. A path without Submit fails by definition.

For all 22 successful XY paths we then allowed each point to move independently. Twenty-one kept exactly the same actions. Cell 03 admitted 40 schedules. Ten retained both Lift and Transfer, ten retained only Lift, ten retained only Transfer, and ten retained neither. Only the first ten passed. Choices later in the trace, including early submission, did not change this separation.

The schedules have unequal multiplicities. If integer vertical errors are independent and uniform from −8 to 8, each key click survives 12 of 17 positions. Both survive with probability 144/289. If all clicks share one uniform shift, the two safe intervals overlap at seven positions, giving 7/17. Both are hypothetical noise models. We did not estimate a noise distribution from agent behavior.

[64 new simulations](../dist/research/point-jitter-20261220.json) cover both tests. We reused exact within-trace matches. The first command below verifies the released data offline. Further commands rerun those new schedules with AutoBio.

```sh
python3 scripts/verify_jitter.py
out=$(mktemp -d)
MUJOCO_GL=egl python3 scripts/replay_jitter.py "$out"
python3 scripts/verify_jitter.py "$out" "$out.json"
```
