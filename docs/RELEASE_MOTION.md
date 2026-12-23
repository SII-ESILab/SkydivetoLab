# Do passing transfers follow the same trajectory?

[Compare paths and move the submission clock](https://haochengwang23.github.io/SkydivetoLab/results.html#release-motion) · [Height samples](../dist/research/release-motion-20261220.json) · [One-second hold](../dist/research/release-settling-20261220.json)

## Original agent runs

Of 24 baseline transfer attempts, 17 pass under the rule actually used during the run. We take the executed actions from each of these successes. Eight distinct pairs of program and scene remain after removing duplicates. The [scene study](TRANSFER_SCENES.md) supplies the complete catalog and original checkpoint digests. In this analysis we sample simulated body height every 2 ms, starting immediately after horizontal travel and ending at the last gripper action before withdrawal. This includes Open when a program uses it instead of Release. Peak downward speed is the largest decrease in height between adjacent samples in millimeters divided by two, in m/s. No velocity smoothing is applied.

| Ending | ID | XY | Peak downward speed |
|---|---:|---:|---:|
| Lower before opening | 10 | 5 | 0.182–0.198 m/s |
| Open directly after travel | 1 | 1 | 1.370 and 1.391 m/s |

The direct releases are both Qwen3-VL-Plus on seed 212. Cell 24 uses ID and cell 25 uses XY. Cell 25 also repeats Approach. The other five models all lower the tube in their successful runs. Shared paths, one scene for both direct releases and conditioning on success preclude a model ranking from these observations.

## Does the movement matter, or just the delay?

In an exploratory follow-up, we reuse seeds 1601–1608. We know from the scene study that programs 2 and 7 pass on all eight. The comparison starts from matching state digests through horizontal travel. We run each condition on a separate reset and rotate order by scene. Lower is program 2. Direct omits Lower (program 7). Wait holds the grip command for exactly the duration of Lower in that scene, 680–711 steps. All three follow with Release, Withdraw and Submit. The checker tests horizontal error below 15 mm and height strictly between 829 and 831 mm. We then continue for one second with unchanged commands.

| Action | Pass at submit | Pass after 1 s | Median peak speed | Range |
|---|---:|---:|---:|---:|
| Lower | 8/8 | 8/8 | 0.188 m/s | 0.175–0.201 |
| Wait | 7/8 | 8/8 | 1.388 m/s | 0.915–1.390 |
| Direct | 8/8 | 8/8 | 1.389 m/s | 1.006–1.390 |

Both alternatives exceed the speed of Lower in every scene. Equal elapsed time before release therefore does not explain the lower speeds. No clock reversal or peak cap separation over one meter occurred. These velocities describe simulated motion. The study does not measure force or physical damage.

## Why did one verdict change?

On seed 1604, Wait ends at height 855.115 mm with 1.658 mm horizontal error. We replay this one exception and check each of the next 500 steps. All previous checkpoint digests, including the end of the extra second, match. The first passing sample comes at 296 ms. The check fails again at 302 ms and then passes from 364 ms through 1000 ms. The recorded grade at submission remains a failure. The hold file contains successive triples of horizontal error in mm, height in mm and the Boolean predicate, starting at 2 ms.

## Reproduction

The first command checks both data files offline using Python alone. The optional replay commands use the same local AutoBio environment as the scene study with MuJoCo 3.3.0. Commands run from the repository root. Renders are optional and are checked against the original samples.

```sh
python3 scripts/verify_motion.py
out=$(mktemp -d)
export MUJOCO_GL=egl
python3 scripts/replay_motion.py "$out/matched" 1 0
python3 scripts/replay_success_motion.py "$out/original"
python3 scripts/verify_motion.py "$out/matched" "$out/original" "$out/motion.json"
python3 scripts/replay_settling.py "$out/motion.json" "$out/hold.json"
python3 scripts/replay_success_motion.py "$out/original" "$out/frames"
```
