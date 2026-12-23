# Does an unchanged EDS screen prove the reading is stale?

[Compare screens](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-identity) · [24 submissions](../dist/research/eds-identity-20261220.json) · [Single-click controls](EDS_GRID.md) · [Earlier history test](EDS_RETARGET.md)

An unchanged reading cannot distinguish a valid measurement of the same phase from a measurement at an unmapped pixel in this simulator. A rule that rejects every unchanged spectrum would flag all six unmapped selections. It would also reject all six valid neighbors and all six exact repeats.

First measure a point with composition table 6. Reopen the micrograph, scroll to the original position, then select a second point. We chose the four alternatives from independent first-click measurements on each viewport. Each trial starts fresh. We repeated the 12 cases in reverse order. Every submission passed all four workflow checks.

| Second location | Table when measured first | Table after 6 | Unchanged spectrum, labels and table | Same screen as exact repeat |
| --- | ---: | ---: | ---: | ---: |
| Same pixel | 6 | 6 | 6/6 | 6/6 |
| One screen pixel away, same phase | 6 | 6 | 6/6 | 5/6 |
| Unmapped | None | 6 | 6/6 | 5/6 |
| Different phase | 7 or 13 | 7 or 13 | 0/6 | 0/6 |

In five of six width–order pairs, the repeat, valid neighbor and unmapped selections yielded identical full screenshots. In the first 1440-pixel block the latter two each differed from the repeat at seven pixels near the upper left. Switching phases changed 25,055 to 28,431 pixels. Comparisons use decoded RGB pixels after the second composition table opens.

The second press is a trusted mouse event on the micrograph. We match its coordinates, source pixel and color to independent controls, then compare the plotted path, element labels and table identity. Evaluating whether the selected location has a valid reading requires this extra evidence. These controls assess the interface and its scorer, not physical instrument accuracy.

Run `python3 scripts/verify_eds_identity.py` for the offline checks. Viewport hashes and changed-pixel counts are extracted measurements. Recomputing them requires the local screenshots. To generate the point pairs, use rows 5→5, 5→6, 5→4 and 5→1 in each six-row block of the [grid data](../dist/research/eds-grid-20261220.json), then run the [reselection protocol](EDS_RETARGET.md) with zero pause and restored scrolling.
