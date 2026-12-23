# When does a tube touch the rack and still pass?

[Explore the matched scenes](https://haochengwang23.github.io/SkydivetoLab/results.html#rack-clearance) · [Download both series](../dist/research/rack-clearance-20261220.json)

In scene 1507 the tube touched the source rack for one 2 ms physics step during horizontal travel at a requested lift of 57 mm. The tube passed. At 58 mm we saw no contact with either rack during the same phase, and the tube failed. Its horizontal error at submission was only 5.8 mm, but its height was 860.3 mm. The native check requires a height strictly between 829 and 831 mm and a horizontal error below 15 mm. At 59 mm it passed again.

## Matching time from Grip to horizontal travel

In the [earlier experiments](LIFT_HEIGHT.md) waiting for the duration of a full lift never delivered a tube. Shorter lifts also took less time. We now hold the gripper at its last command after each lift for exactly the remaining steps to match the 75 mm path on the same seed. All paths on a seed start with identical recorded state through Grip. We match time up to the start of Transfer. Speeds along the path and the time spent stationary can still vary.

We measure contact between the **tube body and the source rack** during the horizontal Transfer action. A step contributes once even if several collision pairs are active. The destination rack is recorded separately. The gap diagnostic measures the 3D distance between cap and body origins. It uses a threshold of 15 mm and is distinct from the final horizontal position check.

### Twelve existing scenes, 5 mm increments

We sampled six heights per seed from 50 through 75 mm inclusive. All 12 reference paths at 75 mm matched their earlier checkpoints, and the 12 paths at 50 mm matched the earlier lift before the pause. The added 186–188 ms at 50 mm changed no final pass. Both the original and paused runs failed on all 12 seeds, including the 10 free of flags in both conditions.

| Lift (mm) | Source contact | Destination contact | Gap above 15 mm | Final pass |
|---:|---:|---:|---:|---:|
| 50 | 12 | 10 | 12 | 0 |
| 55 | 12 | 12 | 12 | 0 |
| 60 | 0 | 0 | 0 | 12 |
| 65 | 0 | 0 | 0 | 12 |
| 70 | 0 | 0 | 0 | 12 |
| 75 | 0 | 0 | 0 | 12 |

The 24 short lifts touched the source on the first recorded Transfer step. Median cumulative duration was 617 ms at 50 mm and 544 ms at 55 mm. At 50 mm the cap was horizontally near the destination in all 12 trials immediately before lowering, while every body missed. None of these 72 simulations was flagged.

### Eight fresh scenes, 1 mm increments

The 55 to 60 mm contrast in the first six completed scenes motivated a finer study on seeds 1501–1508. Each seed has a new 75 mm reference, followed by the other six heights in rotated order. The table retains all eight observations per row. Near and Pass use the final state. Contact uses the preceding horizontal movement only.

| Lift (mm) | Source contact | Destination contact | Final body near | Final pass | Pass on six unflagged scenes |
|---:|---:|---:|---:|---:|---:|
| 55 | 8 | 8 | 0 | 0 | 0 |
| 56 | 8 | 8 | 3 | 1 | 1 |
| 57 | 3 | 1 | 8 | 8 | 6 |
| 58 | 0 | 0 | 8 | 7 | 5 |
| 59 | 0 | 0 | 8 | 8 | 6 |
| 60 | 0 | 0 | 8 | 8 | 6 |
| 75 | 0 | 0 | 8 | 8 | 6 |

Four of 19 runs with source contact succeeded. Scene 1503 passed at 56 mm with 462 ms of cumulative source contact, measured across 231 steps. At 57 mm the other three had 2, 14 and 2 ms of source contact on seeds 1505, 1506 and 1507. Of 37 runs without source contact, 36 passed. The one exception is the 58 mm run on scene 1507. These observations cannot tell us that any particular contact caused failure, or establish a clearance requirement on hardware.

We flagged any cap–body origin separation above 1 m or a reversal of the clock at any step. At 55 mm the first flag occurred during Withdraw on 1501 and Release on 1502. A clock reversal also occurred on 1502. Both records reached submission. Removing all seven conditions for each affected seed preserves the four contact passes and the one failure without contact. The three web images illustrate the exception after withdrawal. We reproduced all measured checkpoints and contact intervals on those paths before rendering with a shared camera.

## Reproduce

The study uses the [same environment](DISPATCH.md) as the other AutoBio transfers. These are scripted simulations with no model calls or changes to live scores. Run the audit from the repository root with Python 3 and the standard library.

```sh
python3 scripts/verify_lift_height.py
python3 scripts/verify_rack_clearance.py
```

The released extract includes both protocol texts and hashes. The arrays in contacts contain the total number of steps, first step and last step. Step numbers start at one. For the fine series, intervals contains every inclusive range so the totals can be recomputed. The earlier series contains summaries only. The collection script consolidates the two runs. For a fresh experiment with AutoBio and MuJoCo 3.3.0 installed, use the following commands.

```sh
out=$(mktemp -d)
mkdir "$out/summary"
python3 - "$out" <<'PY'
from pathlib import Path
import sys,json
data=json.loads(Path("dist/research/rack-clearance-20261220.json").read_text())
for group,name in [("coarse","plan.txt"),("fine","fine.txt")]:
    (Path(sys.argv[1])/name).write_text(data[group]["design"])
PY
MUJOCO_GL=egl python3 scripts/rack_clearance.py "$out"
python3 scripts/verify_rack_clearance.py "$out"
```
