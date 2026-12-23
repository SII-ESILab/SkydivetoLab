# Does a preferred button position carry over to new scenes?

[Switch the coordinate rule](https://haochengwang23.github.io/SkydivetoLab/results.html#row-test) · [24 responses](../dist/research/row-test-20261220.json) · [Initial exchanges](INTERVENTIONS.md)

In an earlier DeepSeek experiment, Release had more hits near the bottom and Unscrew had more near the top. We tested this preference on two fresh AutoBio starts, 241 and 242. DeepSeek hit 3/4 targets at the previously favored positions and 4/4 at the alternatives. This small follow-up gives no advantage to the proposed layout.

| Model | Letter B | Grid, row 2 | Grid, row 8 | Prior choice / opposite | After unit selection |
| --- | ---: | ---: | ---: | ---: | ---: |
| GLM-5.4 | 8/8 | 0/4 | 0/4 | 0/4 · 0/4 | 8/8 |
| Qwen4-Max | 8/8 | 4/4 | 4/4 | 4/4 · 4/4 | 8/8 |
| DeepSeek-V4.1-Flash-1214 | 8/8 | 4/4 | 3/4 | 3/4 · 4/4 | 7/8 |

Only one of 12 pairs changed hit status between scenes. On Release at row 8, DeepSeek returned y = 755 on scene 241 and 832 on 242. The 0–1000 instruction converts these to 482 and 532 pixels. The button spans 502 through 559. Each scene was queried once per condition, so sampling can also cause disagreements.

## What was held fixed?

Four independent scripted runs executed six commands before taking a picture. All four subsequently passed using scripted commands. We swapped the entire B and H buttons on menu 211 while holding the left 704 pixels fixed. Both operations now move from row 2 to row 8. The earlier Release comparison used row 9. Camera pixels and simulated state differ by scene. Menu pixels are equal across scenes within each task and row. The two tasks differ in both the view and other menu entries.

All models received the same instruction to name and locate the specified operation. The unit selector from [menu 212](DECODER_TRANSFER.md) uses agreement with self-reported letters on previous runs. It selects pixels for GLM only. Rereading the existing responses changes 15/24 point hits to 23/24, including every GLM miss. The models made no decisions about the next operation, and these responses did not drive the robot.

The interleaved run used 19,075 reported tokens, comprising 8,067 for GLM, 6,516 for Qwen and 4,492 for DeepSeek. There were no retries or missing replies. Run `python3 scripts/verify_row_test.py` offline to check the paired frame digests, learn the unit choice again and recompute the table. The extract includes the SHA-256 of the frozen plan. It excludes raw renders and service logs.
