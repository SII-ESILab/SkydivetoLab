# How much of an incorrect transfer can the controller undo?

[Compare the two paths](https://haochengwang23.github.io/SkydivetoLab/results.html#late-lift) · [Paired records](../dist/research/late-lift-20261220.json) · [Original dispatch experiment](DISPATCH.md)

On turn three of transfer trace 10 the Kimi response names Lift while its coordinates select Transfer. We use those two commands to construct a timed intervention. No model sees the new scenes or offers a correction. Times below refer to physics steps, independent of API delay.

We start from the same Grip state and either hold the previous command or start the horizontal transfer. At the specified time we interrupt that operation. The controller plans a 100 mm lift from the current pose, then transfers the tube, lowers it, releases, withdraws and submits. Only time before the lift is matched. The rest of each trajectory can differ. The position check requires a horizontal error below 15 mm and a tube body height strictly between 829 and 831 mm.

| Before lifting | 0 ms | 100 ms | 200 ms | 300 ms | 400 ms | 600 ms |
|---|---:|---:|---:|---:|---:|---:|
| Wait | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| Start Transfer | 8/8 | 8/8 | 8/8 | 4/8 | 0/8 | 0/8 |

The eight scene seeds 1601–1608 each have one shared zero reference and five pairs, yielding 88 fresh runs. All eight references reproduce every checkpoint of list 2 in the [earlier study](TRANSFER_SCENES.md). All results persist one second after scoring. The time grid shows a transition in these scenes. It does not establish a universal deadline.

At 300 ms the body and cap origins were 4.85–6.57 mm apart in the four recoveries and 6.95–7.54 mm apart in the four failures. This separation was noticed after inspecting the outcomes. Additional placements are needed to test whether it predicts recovery. At 400 ms four tubes finish above the height interval. Four remain near the original rack at a valid height but miss the target horizontally by over 360 mm. All eight separations were still below 15 mm when interrupted. The gap and the final horizontal error measure different quantities.

## A simulation limit behind two incomplete transfers

The original 112 runs had two unknown outcomes on seed 1602. Lists 0 and 6 start the same lateral move immediately after Grip. Both exhausted MuJoCo's 15 MiB arena after 2335 completed steps. We repeated these two failures at the default size, then ran lists 0, 6, 2 and 7 on seeds 1601, 1602 and 1603 at 64 MiB and again at 128 MiB in reverse order. Each size pair agrees in recorded physics state hashes, scores and warning counts. The ten previously complete cases per size also match their original checkpoints. The interrupted paths match the default replay through step 2335.

Both previously incomplete paths reach submission and fail at both larger sizes. Peak counts reach 442 contacts and 1333 constraints. The cap and body separate by over one metre, which limits interpretation of the later simulated motion. We keep the earlier scores unknown. All 88 timing trials use the same 64 MiB setting.

## Replication

From the public repository root, run the first command for offline verification with Python. Replaying requires the local AutoBio setup and MuJoCo 3.3.0. The two workers split the recovery cases by index. Each condition starts from a new reset. Keep the rendered frames in the local run directory. The public record stores their hashes and the numeric checkpoints.

```sh
python3 scripts/verify_late_lift.py
mkdir -p /tmp/arena/runs /tmp/recovery/runs /tmp/recovery/frames
export MUJOCO_GL=egl OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 scripts/replay_arena.py /tmp/arena
python3 scripts/replay_late_lift.py /tmp/recovery 0 2
python3 scripts/replay_late_lift.py /tmp/recovery 1 2
python3 scripts/verify_late_lift.py /tmp/arena /tmp/recovery
```
