# First observation audit

In the six-model instrument comparison, an experimental run could spend its first request before Chrome had rendered the page. We audited all 1,405 input frames with logged responses in the 44 started runs. Four failed preflights had no logged response. Each PNG hash matches its turn in the released trace. There are 36 scored starts and eight interrupted starts.

| First observation | Scored | Submitted | Unsubmitted | Interrupted | All starts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nearly uniform | 23 | 4 | 19 | 6 | 29 |
| Other | 13 | 5 | 8 | 2 | 15 |

Neither group contains a full pass. We retain all original scores. Removing the 23 affected scored runs leaves 0/13 passes. Submission rates differ, but the groups differ in model and task composition. Only one model and task combination has both guidance conditions scored with a nonuniform first frame. A rerun is needed to measure any causal effect of rendering delay.

## Measurement

The previous check accepted a setup screenshot when its grayscale standard deviation exceeded 8 on the 0–255 scale. A thin window edge can meet that threshold on its own. We repeated the test inside a four-pixel margin of each 1280 by 900 frame. We selected the margin after inspecting the first screenshots. Across 44 setup captures, 37 failed this interior test. Eight of the 37 recovered by the first request.

All 29 flagged input frames occurred at turn one. In each, one gray level filled over 99.9% of the interior and full-screen deviation exceeded 8. All 29 next observations passed the contrast test. The first replies comprised 15 waits, 13 clicks and one invalid response. The timing or effect of a click on an interface that is still loading cannot be inferred from its input screenshot. Contrast alone cannot prove that a simulator is ready.

The updated runner waits for interior contrast at setup and checks the first actual input before calling the model. Four fresh local launches with a mock policy, one per workflow, passed both checks. These are infrastructure tests. They add no model scores.

## Repeat the audit

Run `python3 scripts/audit_startup.py` to join the released measurements to the paired traces by cell, turn and hash. The JSON contains grayscale statistics and digests only. To measure original captures in an authorized local copy, install Pillow and run `python3 scripts/audit_startup.py PATH_TO_PAIRED output.json`. The source PNGs remain private.
