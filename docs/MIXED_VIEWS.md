# Should two clicks come from the same view?

[Button swap study](INTERVENTIONS.md) · [96 original replies](../dist/research/button-swap-20261220.json) · [Three-draw means](POINT_MEAN.md)

We revisited 32 robot screens with three DeepSeek replies each. The named operation is fixed. We ask whether the average of two clicks lands inside its button more often if one reply sees a different camera crop or a rotation of the other rows. Our expectation that changing cameras would help did not hold in the aggregate.

| Two draws from different blocks | Original row | Swapped row | Total |
|---|---:|---:|---:|
| Same screen | 44/48 | 38/48 | 82/96 |
| Change camera | 42/48 | 40/48 | 82/96 |
| Rotate other rows | 44/48 | 44/48 | 88/96 |
| Change both | 44/48 | 42/48 | 86/96 |

We hold the target rectangle fixed. Rotation moves the other seven buttons by two positions, keeping both exchanged rows in place. Rotating the other rows accounts for two more hits on Lift and four on Unscrew. Release and Support show no net change. The aggregate increase is confined to the exchanged layout. These are simulated screen decisions with the operation supplied. They do not measure completion rates.

For each screen, anchor one response and pair it with a reply from another block. Hold the second block fixed across conditions. Convert both normalized points to screen pixels, then round their coordinate-wise average to nearest integer with ties to even. Include button edges. There are six ordered block pairs for each anchor screen. Each distinct pair occurs twice, once per direction, so the table divides the counts by two. Pairs share responses.

The verifier prints hits, gains and losses relative to matching the exact screen, retaining direction for the paired changes. Across 192 directed comparisons, switching camera gains 15 and loses 15. Rotation gains 22 and loses 10. We also tested moving the target and translating the second click back by its known displacement. This diagnostic gives 86/96. It requires the target position and is excluded from the table.

    python3 scripts/verify_mixed_views.py
