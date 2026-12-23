# Does the starting slot matter when the gripper skips Lift?

[Inspect the crossed slots](https://haochengwang23.github.io/SkydivetoLab/results.html#rack-slots) · [Download the measurements](../dist/research/pads-20261220.json)

## Replaying the transfer

The [controller study](DISPATCH.md) preserved 72 outcomes. We replayed the two schedules with a single Transfer on all 23 comparable scenes. We excluded scene 1210 because its edited paths had a simulation clock reset. Each of the 46 replays reproduced every original operation boundary including the recorded state hash. These are controller diagnostics and add no model attempts.

With Lift, both pads touched the cap at the end of Transfer in all 23 scenes. Without Lift, the gripper pinch site still finished within 0.05 mm of the horizontal target in every scene. What arrived with it depended on where the tube began.

* In all five starts on the source edge nearest the destination (y = −128 mm), neither pad touched the cap during the last 1.056–1.490 simulated seconds of Transfer. In scene 1209 the pinch site finished within 0.01 mm while the cap was 136.29 mm away.
* In the other 18 starts both pads touched the cap at the end of Transfer. All 18 caps were within 15 mm horizontally. In scene 1201 the error rose from 9.71 to 32.15 mm during release. The other 17 remained near the destination at submission. In those 17, the body remained over 330 mm away.

A momentary loss of contact can reverse. We count distinct left and right pads touching the cap at the operation boundary and measure the final uninterrupted interval with neither pad. Contact alone cannot establish a successful grasp.

## Moving the two slots

We fixed the design before collecting this second sample. For each of eight new arm initializations (1301–1308), we crossed two source and two destination slots. We omitted Lift in every trial. The four horizontal x-coordinate pairs occurred twice each. All four cells per seed have the same initial joint positions and controls. Each cell below contains eight runs. Distances are horizontal errors at the end of Transfer.

| Source y (mm) | Target y (mm) | Both pads | Cap <15 mm | Body <15 mm | Flagged |
|---:|---:|---:|---:|---:|---:|
| -128 | 200 | 0 | 0 | 0 | 4 |
| -128 | 236 | 0 | 0 | 0 | 2 |
| -164 | 200 | 8 | 8 | 0 | 0 |
| -164 | 236 | 6 | 6 | 0 | 0 |

The primary comparison moves the source and target together from (−128, +236) to (−164, +200) mm. Within a seed, this holds the x displacement and the 364 mm y displacement fixed. Both pads went from absent to touching in 8/8 pairs. The result is 6/6 if we remove both members whenever either run was flagged. The other two cells test each source against the same target. The primary comparison changes both absolute positions, so it cannot isolate the source on its own.

We retained every run and marked a clock reversal or a cap–body origin separation above 1 m at any simulated step. Flagged trials by seed and (source y, target y) were 1301 (-128, 236), 1301 (-128, 200), 1304 (-128, 200), 1306 (-128, 236), 1306 (-128, 200), 1307 (-128, 200). All six exceeded 1 m. The last also reset the clock during lowering. The native body-position test passed in 0/32 submissions. The anomalies limit interpretation of simulator behavior as physical motion.

## Reproduce

Run `python3 scripts/verify_pad_contacts.py` from the repository root to check the published data against the earlier controller trials. For fresh local simulations use the same AutoBio installation and MuJoCo 3.3.0 as the [controller study](DISPATCH.md). The observer compares complete records with the earlier run, so numerical differences between environments can cause it to stop.

```sh
python3 scripts/observe_pad_contacts.py /tmp/contact-study
python3 scripts/rack_slots.py /tmp/slot-study/runs
python3 scripts/export_pad_contacts.py /tmp/contact-study /tmp/slot-study > /tmp/contacts.json
```

The export contains the two measurement arrays. The published JSON adds protocol texts and file hashes. In each replay, `ends` lists the number of touching pads followed by horizontal pinch, cap and body errors in mm. The `changes` array records each change in pad count during Transfer in simulated milliseconds. The `trace` array samples time in milliseconds and three errors in mm for display. All measurements use the native simulation clock.
