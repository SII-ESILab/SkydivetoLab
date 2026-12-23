# Do command sequences transfer to new rack placements?

[Inspect each scene](https://haochengwang23.github.io/SkydivetoLab/results.html#dispatch) · [Data](../dist/research/transfer-scenes-20261220.json) · [Recorded dispatches](DISPATCH.md)

We took all 24 transfer traces from the six-model study. Each trace was decoded twice on its original menu, once by button ID and once by point. We held the requested operations fixed while changing the physical seed. The controller still uses object poses. Models received no new images and made no new decisions.

Eight of the 48 lists never submit and cannot pass. The remaining 40 contain 14 distinct skill lists. Idle turns do not advance the simulator. We collapsed repeated lists within a scene, keeping all rejected operations. Before testing, 16 original list–seed combinations reproduced the timestamps, errors and predicates of all 40 submitted paths.

We ran the 14 lists on seeds 1601–1608 in rotating order. Each seed gave a different source and target placement pair. Of 112 simulations, 110 reached submission. All 110 preserved the original outcome, with seven successful lists per scene. Waiting 500 more physics steps (one second) changed none of these decisions. No completed run showed a clock reversal or a peak cap-to-body separation above one meter.

| Answer source | Rule | Passed | Failed after submission | Did not submit | Unknown |
|---|---|---:|---:|---:|---:|
| ID | ID | 88 | 7 | 0 | 1 |
| ID | XY | 40 | 54 | 0 | 2 |
| XY | ID | 56 | 8 | 32 | 0 |
| XY | XY | 48 | 16 | 32 | 0 |

Each row expands the same 12 traces over eight placements. Counts reuse the same physics runs and do not support independent-trial inference. On ID traces the difference ranges from 47 to 48 passes out of 96. One unknown is common to both rules and cancels. The other could add one XY pass.

## Exceptions and controls

Seed 1602 exhausted MuJoCo's constraint stack during Transfer in lists 0 and 6. List 0 serves both rules on the same trace, hence three unknown cells. After the first exception we added a handler for this specific failure, repeated that case under unchanged physics and kept the reproducible abort. Two interrupted workers resumed from completed files.

The usual sequence (list 2) explicitly lowers the tube before release. List 7 omits Lower. Both passed all eight placements, with horizontal errors of 0.726–1.338 mm and 0.299–1.076 mm respectively at submission. This comparison concerns a position check in simulation. It says nothing about safe handling of a physical specimen.

## Verification

The offline command checks every stored outcome and joins it to the source traces. To rerun, use the same local AutoBio checkout and MuJoCo 3.3.0 environment as the original replay. Each record includes its source hash and the status before and after the extra second.

```sh
python3 scripts/verify_scenes.py
out=$(mktemp -d)
MUJOCO_GL=egl python3 scripts/replay_scenes.py "$out" 1 0
python3 scripts/verify_scenes.py "$out" "$out.json"
```
