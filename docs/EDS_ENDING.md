# Why did the composite image stay gray?

[Compare the final points](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-point) · [16 controlled submissions](../dist/research/eds-ending-20261220.json)

In the original Area run, GLM-5.4 cell 35 submitted after Maps with three of four checks. The dialog was still open. Turns 37 and 38 gave (815,381) and (143,316) on the requested 0–1000 grid. Scaling to screen coordinates gave (1042,343) and (183,284). Both clicks hit the overlay. The recorded final image was still the backscattered electron image. No composite was displayed.

We reconstructed the Maps dialog with a script. The setup includes the recorded gap click before Maps. This already earns S6 through the [text matching issue](EDS_CREDIT.md). We decoded each of the two replies either on the grid or as literal pixels, then submitted immediately or tried one extra click at the center of Composite before submitting. All 16 decisions began from an identical screenshot digest across two blocks in reverse order. Each entry below was observed once per block.

| Turn 37 | Turn 38 | What the pointers reached | Submit | With an extra Composite click |
|---|---|---|---:|---:|
| Grid | Grid | Overlay, overlay | 3/4 | 3/4 |
| Grid | Pixels | Overlay, overlay | 3/4 | 3/4 |
| Pixels | Pixels | Close, disabled Composite | 3/4 | 3/4 |
| Pixels | Grid | Close, Elements | 3/4 | 4/4 |

Only the last sequence with the extra click displayed a decodable 1024 × 739 composite. A pointer over a disabled button does not activate it. This is a test of alternative actions on one matched state. It cannot identify which coordinate convention the model intended or how it would respond to a changed screen. The original 3/4 grade stands.

## Verification

The first command checks the original point pair and the two blocks offline. Reproduction requires the pinned instrument bridge, a dedicated 1280 × 900 virtual display and headed Chrome in kiosk mode with scrollbars visible. Set CHROME_BIN and start the local bridge on 8767. The browser checks the button and dialog geometry before replay. The initial development batch of seven was excluded because one layout had a 65-pixel scroll discrepancy. An additional geometry check halted before action. Both inner scroll containers were then aligned. Public records include measurements and digests only.

```sh
python3 scripts/verify_eds_ending.py
out=$(mktemp -d)
node scripts/eds_ending.cjs "$out" 8767 1
node scripts/eds_ending.cjs "$out" 8767 2
python3 scripts/verify_eds_ending.py "$out"
```
