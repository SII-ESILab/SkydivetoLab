# When does a pointing correction transfer?

A model that names H can still click E. For a 1024 × 640 screen, GLM-5.4 reported (861, 528) for Lift on the transfer panel. Scaling from 0–1000 lands at (881, 337), on Transfer. Reading the same pair as pixels hits Lift. We tested how far this observation generalizes on archived replies and frozen robot sequences. No new model requests or changes to original grades.

## Learning the mapping

For each model and test menu seed (211 or 212), use only valid baseline turns from the other seed, pooling both tasks and both control rules. The training target is the center of the button the model itself named, even if that choice was wrong. No test letter is used to correct the point.

* Grid scales x by 1023/1000 and y by 639/1000.
* Fitted retains grid x and replaces y by the least-squares line from reported y to row center.
* Raw treats both numbers as image pixels.
* Selected chooses raw only if it reproduces more training letters than grid. Only GLM chooses raw, with 37 vs 7 matches on seed 212 and 35 vs 5 on 211.

Round coordinates to the nearest pixel and include rectangle edges. The supplied target determines a screen hit. The one malformed grid reply (Qwen4-Max, cell 51) remains a miss. Each swapped layout is derived from 211 and uses training seed 212. A secondary check holds out the camera seed instead. Scene and task elements can recur. No primary test image has the same digest as one of that model's training images in its fold.

## Instructed targets

| Replies | Grid | Fitted | Gained / lost | Raw | Fit by camera | New pixel prompt |
|---|---:|---:|---:|---:|---:|---:|
| GLM-5.4 (16) | 2 | 13 | 12 / 1 | 15 | 11 | 15 |
| Qwen4-Max (16) | 15 | 15 | 0 / 0 | 0 | 15 | 16 |
| DeepSeek-V4.1-Flash (16) | 10 | 4 | 2 / 8 | 1 | 11 | 10 |
| DeepSeek repeats (64) | 40 | 23 | 10 / 27 | 5 | 37 | — |
| DeepSeek layout study (96) | 71 | 51 | 16 / 36 | 7 | 56 | — |

The final column uses 48 separate responses to a pixel instruction on matching images. The other columns reuse 208 grid responses on 40 distinct images. By digest, 24 images recur three times, eight seven times and eight ten times. These counts measure behavior on repeated screens. For the 32 DeepSeek repeats whose camera and menu seeds coincide, the fit gives 13 hits vs 19 on grid. For the remaining 32 it gives 10 vs 21.

The overall DeepSeek layout loss concentrates on the base rows (37 to 16 hits out of 48), with little net change after exchange (34 to 35). For Support in row 1, grid y spans 61–74 pixels inside 40–97. The fitted y ≈ 46.58 + 0.5953 × reported y lands at 104–116. All 12 hits disappear. After moving Support to row 7 (436–493), the fit instead raises hits from 7 to 12. The tested movements and menus are specific to these tasks.

## Fixed robot sequences

We replay each archived reply until Submit or exhaustion. The source rule determines what feedback the agent originally saw. Once trajectories diverge, a live policy could respond differently. These are counterfactual replays. A separate live transfer pair per model on scene 213 is described in the coordinate study.

| Replay rule | From XY | From ID | Total passes / completed | Gains / losses vs grid | Changed sequences |
|---|---:|---:|---:|---:|---:|
| Grid | 12/36 | 10/36 | 22/72 | — | 0 |
| Fitted | 11/36 | 12/36 | 23/72 | 2 / 1 | 33 |
| Raw | 0/35 | 3/35 | 3/70 | 3 / 22 | 72 |
| Selected | 12/36 | 13/36 | 25/72 | 3 / 0 | 12 |
| Letter | 13/36 | 21/36 | 34/72 | 12 / 0 | — |

All three gains under selection come from GLM letter-controlled runs (one baseline, two with the cap procedure). The fit loses a DeepSeek XY transfer. We reuse a simulation only for an identical sequence of turn and skill pairs within the same trace. Of 86 additional schedules, 84 completed and two raw controls stopped at an unreachable arm pose (baseline cells 0 and 1, one per origin). Both had failed under grid. Their raw outcomes remain null and are omitted from paired changes. Simulator warnings about gimbal lock were retained during collection. No retuning or resampling followed these warnings.

## Reproduce

From the repository root, run these offline checks with Python 3.

```sh
python3 scripts/verify_coordinates.py
python3 scripts/verify_dispatch.py
python3 scripts/verify_decoder_transfer.py
```

The final check rebuilds all fits, hits, schedules, references and scores from the released records, including simulator events in [the extract](../dist/research/decoder-transfer-20261220.json). The four entries of hits and landed are grid, fitted, raw and camera-based fit. The menu field of a fit identifies its test seed. To rerun additional schedules use the same AutoBio and MuJoCo environment as the dispatch study, with a new output folder.

```sh
out=$(mktemp -d)
MUJOCO_GL=egl python3 scripts/replay_decoder_transfer.py "$out"
python3 scripts/verify_decoder_transfer.py "$out" "$out/rebuilt.json"
```
