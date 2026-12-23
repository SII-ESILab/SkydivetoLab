# Can three models agree on one click?

[Replay the coordinates](https://haochengwang23.github.io/SkydivetoLab/results.html#point-pool) · [Replies and layouts](../dist/research/coordinates-20261220/screens.json) · [Decoder selection](DECODER_TRANSFER.md)

On the same 16 screens Qwen4-Max alone hit 15 targets. Averaging its clicks with GLM-5.4 and DeepSeek-V4.1-Flash hit only five. The gap arises before the arm moves. The three models received a named operation and a common coordinate instruction, but one model's vertical coordinates consistently landed above the requested button after scaling.

## Matched comparisons

We matched by image digest, task, stage, target, camera and menu. The four operations are Lift, Release, Support and Unscrew. Each appears with two cameras and two menu orders, crossed. Each model contributes one reply per image under each prompt (96 archived replies). All counts below are out of 16. No new inference or robot actions were used.

| Prediction | Grid | Selected | New pixel prompt |
|---|---:|---:|---:|
| GLM-5.4 | 2 | 15 | 15 |
| Qwen4-Max | 15 | 15 | 16 |
| DeepSeek-V4.1-Flash | 10 | 10 | 10 |
| Mean of three | 5 | 15 | 14 |
| Median of three | 10 | 15 | 16 |
| Mean without GLM | 15 | 15 | 15 |
| Mean without Qwen | 5 | 16 | 14 |
| Mean without DeepSeek | 6 | 15 | 15 |

**Grid** maps a 0–1000 answer to the 1024 × 640 image. **Selected** uses the very same replies. For each model, we choose the decoder agreeing most often with its own button letters on prior baseline traces from the other menu seed. Ties retain Grid. Only GLM switches to raw pixels on both folds. **New pixel prompt** uses separate answers from the same images. It asks for image pixels directly. It does not use decoder selection.

Round each decoded point first. Take a separate mean or median for x and y and round to the nearest integer, ties to even. Both coordinates must be within the target rectangle, including edges. Each rule requires every participating model to provide a valid point. One Qwen grid reply is malformed. Accepting two valid points when the third is missing changes only the Selected aggregates, both from 15 to 16. The omission rows drop one model on every screen and require both remaining replies.

## Where the change comes from

The Grid median recovers five of the mean's misses without losing a hit. With a fresh pixel prompt it recovers two. We then explored how much of this difference survived model-specific decoding. GLM's mean vertical error relative to button center changes from −119.00 to +1.75 pixels with Selected. The three-model mean regains ten hits and loses none. The median regains five and loses none.

| Split | Grid mean | Selected mean | Grid median | Selected median |
|---|---:|---:|---:|---:|
| Menu 211 | 5/8 | 8/8 | 7/8 | 8/8 |
| Menu 212 | 0/8 | 7/8 | 3/8 | 7/8 |
| Camera 211 | 2/8 | 7/8 | 5/8 | 7/8 |
| Camera 212 | 3/8 | 8/8 | 5/8 | 8/8 |

Each split reuses the same 16 images. The Selected mean ties Qwen on these screens. Dropping GLM also gets the Grid mean to 15. This comparison offers no evidence that three calls improve on the best single model. [Averaging repeated draws from DeepSeek](POINT_MEAN.md) asks a different question. Those calls and screens overlap with each other and are not additional independent scenes.

Run `python3 scripts/verify_point_pool.py` from the repository root to recompute the splits, leave-one-out comparisons and paired outcomes. The verifier uses the prior [baseline](../dist/research/screen-20261220/api-robots.json) for selection and excludes exact matches between the test image and that model's training frames.

