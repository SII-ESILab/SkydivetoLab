# Does the preferred row change with the scene?

The [96 original responses](../dist/research/button-swap-20261220.json) cross two scenes, two arrangements of other buttons, four requested operations and two positions of each target. Each combination had three DeepSeek responses. All named the correct letter. A hit means the predicted point landed on the intended operation.

We compared the two positions on one scene, kept the position with more hits, and scored that choice on the other scene. Ties keep the original. Repeat in the other direction. This gives 16 choices with three test replies each. Each response appears once on the evaluation side of a comparison between the two positions. We also tried switching the surrounding layout, and switching both scene and surroundings.

| What changes at test | Keep original | Always exchange | Common choice | Choose by operation |
|---|---:|---:|---:|---:|
| Scene | 37/48 | 34/48 | 35/48 | 41/48 |
| Surrounding buttons | 37/48 | 34/48 | 34/48 | 41/48 |
| Both | 37/48 | 34/48 | 35/48 | 42/48 |

The common choice pools the four operations and chooses whether to exchange the target. The operation-specific choice assumes the requested operation is known. Neither experiment searches for a complete shared menu. Different operations can occupy the same row. These are retrospective comparisons on the same archive.

In the scene comparison, Release accounts for the entire increase. It goes from 5/12 to 10/12, while Lift falls from 8/12 to 7/12. Support and Unscrew stay at 12/12 each. With scene 211 held for testing, the total goes from 19/24 to 20/24. With scene 212 it goes from 18/24 to 21/24. The [separate follow-up](ROW_TEST.md) on two new starts gave DeepSeek 3/4 on previously favored rows and 4/4 on alternatives. It also changed the target letter and row pair. The scene comparison alone cannot justify a fixed layout recommendation.

    python3 scripts/verify_button_choice.py
