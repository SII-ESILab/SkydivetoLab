# Does a second grasp help after returning?

[Compare starts](https://haochengwang23.github.io/SkydivetoLab/results.html#regrip) · [Checkpoints and matches](../dist/research/regrip-20261220.json) · [Parent timing study](RETURN_WINDOW.md)

Opening and closing the gripper recovered one transfer on the initial eight starts. A second set of eight starts did not reproduce that gain. When the arm moved sideways for 450 ms before correction, both waiting and regrasping lost one transfer against lifting directly after the return, in each set.

## What changes

In the AutoBio simulation the gripper starts moving the tube sideways before lifting. We interrupt that motion after 400 or 450 ms and return to the horizontal grasp position. The route runs from (318, −200) to (282, 200) mm. From the same returned state we either lift directly, wait 800 ms, or command open for 400 ms then close for 400 ms. The last two take the same time. We keep the original grasp height and run the same placement sequence.

| Starts | Motion | Direct | Wait | Regrasp | Regrasp vs wait, gains / losses |
|---|---:|---:|---:|---:|---:|
| 2101–08 | 400 ms | 4/8 | 4/8 | 5/8 | 1 / 0 |
| 2101–08 | 450 ms | 4/8 | 3/8 | 3/8 | 0 / 0 |
| 2201–08 | 400 ms | 7/8 | 7/8 | 7/8 | 0 / 0 |
| 2201–08 | 450 ms | 7/8 | 6/8 | 6/8 | 0 / 0 |

Start 2103 accounts for the gain. At the longer delay, 2106 and 2203 each pass only with a direct lift. The same two pads contact the cap after the return, after waiting and after closing again. Contact drops to zero on opening. This confirms a physical change in the simulator even when the final score is unchanged. All outcomes persist after one extra simulated second.

The initial comparison reuses 16 direct returns and adds 32 runs. We specified a separate replication with all 48 branches on new starts, expecting little or no improvement against waiting. The results apply to this route and these starts. No new agent calls were made. Each matched record lists direct, wait and regrasp in order. Pad counts use return, wait, open and reclose. Gap is the distance in millimeters between cap and tube origins.

## Reproduction

Run the first command offline. The remaining commands require the [rack setup](RACK_ROWS.md), MuJoCo 3.3.0 and a working copy. Each step is 2 ms. The verifier checks the recorded state through the return, duration, warnings, submission and final position. A dash reuses the original public direct returns. A directory of timing replays can replace it.

    python3 scripts/verify_regrip.py
    out=$(mktemp -d)
    export MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python3 scripts/replay_regrip.py "$out/initial" 2101
    python3 scripts/replay_regrip.py "$out/replication" 2201
    python3 scripts/verify_regrip.py - "$out/initial" "$out/replication"
