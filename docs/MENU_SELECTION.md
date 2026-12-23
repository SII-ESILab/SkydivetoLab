# Can a menu choice transfer to another scene?

[Switch the tie rule](https://haochengwang23.github.io/SkydivetoLab/results.html#menu-selection) or [inspect the four comparisons](../dist/research/menu-selection-20261220.json). Run `python3 scripts/verify_menu_selection.py` to recompute the table. The inputs are [128 repeated requests](../dist/research/coordinates-20261220/repeats.json) and [96 button exchanges](../dist/research/button-swap-20261220.json). No new model requests were made.

DeepSeek was given the target operation. On each task we choose a single menu from the eight grid points per menu on one scene, then score the other scene. We repeat with the two scenes reversed. Transfer combines Lift and Release. Cap removal combines Support and Unscrew. The selection uses no pixel-prompt answers or button exchange answers. The analysis was designed after viewing the original results. It measures localization on fixed screens only.

| Task | Selection scene | Grid hits on menus 211 / 212 | Test scene | Grid 211 / 212 | Pixels 211 / 212 |
|---|---:|---:|---:|---:|---:|
| Transfer | 212 | 6 / 6 | 211 | 3 / 6 | 7 / 8 |
| Transfer | 211 | 3 / 6 | 212 | 6 / 6 | 7 / 6 |
| Cap removal | 212 | 8 / 3 | 211 | 7 / 1 | 4 / 3 |
| Cap removal | 211 | 7 / 1 | 212 | 8 / 3 | 4 / 3 |

Each count above is out of eight. On the original grid, menu 211 wins both cap comparisons. It loses one transfer comparison and ties the other. Always selecting 211 gives 24/32 hits, matching the scene-based rule when ties go to 211.

| Test | Tie goes to | Chosen | Other | Fixed 211 | Fixed 212 |
|---|---:|---:|---:|---:|---:|
| Grid | 211 | 24/32 | 16/32 | 24/32 | 16/32 |
| Grid | 212 | 27/32 | 13/32 | 24/32 | 16/32 |
| Pixels | 211 | 21/32 | 21/32 | 22/32 | 20/32 |
| Pixels | 212 | 22/32 | 20/32 | 22/32 | 20/32 |
| Row position | 211 | 42/48 | 29/48 | 37/48 | 34/48 |
| Row position | 212 | 45/48 | 26/48 | 37/48 | 34/48 |

For the [row position test](INTERVENTIONS.md) we carry over just the vertical position chosen for each target. The letter moves with the target and the positions of other buttons can differ. Each test task and scene has two operations, two settings for the remaining rows and three draws each. These 96 responses come from the separate swap study. They do not represent another evaluation of the complete original menus.

The two directions reuse scenes. The grid responses used to select in one direction are test responses in the other. Comparisons across columns reuse draws too. With only two scene seeds the rankings and the single tie matter more than the pooled difference.
