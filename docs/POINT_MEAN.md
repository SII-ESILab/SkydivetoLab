# Can three missed clicks yield one hit?

[Inspect the points](https://haochengwang23.github.io/SkydivetoLab/results.html#button-swap) · [Swaps](INTERVENTIONS.md) · [Repeated prompts](COORDINATE_UNITS.md)

In scene 212, DeepSeek correctly named Release in three replies on the base menu with other rows fixed. The button spans y = 106–163 pixels. Its three predictions had y coordinates 101, 93 and 179. All missed. Their rounded mean (883, 124) landed inside the button. The median y of 101 still missed.

We examined the existing replies retrospectively. For each identical screen and instruction we convert individual points to pixels, then round the coordinate-wise arithmetic mean or median of three points. A hit requires both coordinates to land inside the target. No target information enters the averaging rule. The model had been given the operation. No robot ran during these probes.

| Screen set | Scene | Single hits | Median hits | Mean hits |
|---|---:|---:|---:|---:|
| Original grid | 211 | 17/32 | 18/32 | 25/32 |
| Original grid | 212 | 23/32 | 28/32 | 31/32 |
| Pixel prompt | 211 | 22/32 | 22/32 | 20/32 |
| Pixel prompt | 212 | 20/32 | 20/32 | 25/32 |
| Swap study | 211 | 34/48 | 11/16 | 13/16 |
| Swap study | 212 | 37/48 | 14/16 | 16/16 |

In the original menus each of 16 screens has four responses per prompt. All four possible triples per screen contribute. Single hits count the four recorded points once each. The triples overlap and are not independent observations. In the swap study each screen has exactly three responses. Averaging hits 16/16 times on the base row and 13/16 on the exchanged row. Single hits are 37/48 and 34/48. The mean can land between misses, so it can outperform selecting the best existing reply on a given screen.

The grid improves on both scenes. With pixel prompts the direction changes by scene. This analysis reuses 224 responses from one model, with no additional calls. Using the mean in a live interface would require three draws before acting. We have no completion or latency estimate for that policy.

Run `python3 scripts/verify_point_mean.py` with the published [repeat records](../dist/research/coordinates-20261220/repeats.json), [original menus](../dist/research/coordinates-20261220/screens.json) and [exchanges](../dist/research/button-swap-20261220.json). The first hit count in each printed row sums the three individual decisions per triple. Divide by three for the repeated prompts, where each reply occurs in three triples.
