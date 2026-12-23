# How much work survives a second Start?

The agent receives up to 40 calls in 180 seconds, including restarts. The instrument page has its own timer. **Five of nine submissions measure only the final attempt.** Their clocks leave out 10.4 to 41.9 seconds after the first launch. The original scores and budgets stand.

## Two timelines

We checked the 44 paired runs with a response. All 44 contain a click on Start, 38 by turn two. Cell 17 ended at that click. For the other 43, we inspected the next three available inputs. Each showed a recognizable instrument within this window, sometimes underneath a prompt. That does not establish that controls were enabled. Of the 15 [nonblank first screens](SCREEN_STARTUP.md), two show a pale Start button with the generic heading. Contrast alone cannot establish readiness.

| Model | Starts | Saw prompt | Prompt frames / replies | OK clicks | Invalid on prompt |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-VL-Plus | 8 | 8 | 200 / 290 | 6 | 186 |
| DeepSeek-V4.1-Flash | 8 | 5 | 15 / 162 | 15 | 0 |
| Gemini 3.1 Flash-Lite | 7 | 6 | 37 / 180 | 37 | 0 |
| Qwen4-Max | 7 | 4 | 26 / 231 | 26 | 0 |
| GLM-5.4 | 7 | 4 | 13 / 262 | 8 | 0 |
| Kimi K3.1 Pro | 7 | 4 | 42 / 280 | 33 | 0 |
| Total | 44 | 31 | 333 / 1,405 | 125 | 186 |

Pressing Start while an experiment is active brings up a browser confirmation. We found 134 distinct stretches of this message, each immediately following a repeated Start click. Instructions prohibit resetting. Twenty-six runs contain at least one click inside OK. Fourteen scored runs contain no OK click. Four of those submitted and none passed. The other 22 scored runs include five submissions, also with no pass. Eight interrupted runs stay outside this comparison.

A prompt sat over the instrument during 650,453 of 2,859,577 reported tokens and 576.3 s of summed request time. The 29 nearly blank opening frames accounted for 51,197 tokens and 39.4 s. These are costs on the observed histories. Disabling Start could change every later reply, so the difference cannot predict savings or pass rates.

| Cell | Start to submission (s) | Last launch to submission (s) | Instrument log (s) |
| --- | ---: | ---: | ---: |
| 8 | 35.738 | 25.307 | 25.32 |
| 9 | 39.748 | 22.988 | 23.02 |
| 10 | 30.185 | 8.816 | 8.84 |
| 12 | 34.469 | 23.264 | 23.27 |
| 32 | 86.518 | 44.589 | 44.58 |

The first two intervals use response timestamps. The last launch is the final OK click or the first Start if the agent never selected OK. Across all nine submissions the second interval differs from the saved duration by at most 0.033 s. These intervals exclude time before the initial Start. We have no final instrument clock for unsubmitted runs.

## Replaying the loss

We used the two [Point reconstructions](EDS_RETRY.md) after Label and Close. In each of two blocks we visited each state under four conditions, reversing order in block two. All 16 trials began the comparison with a labeled spectrum. The script submitted through the original grader. It recorded the run ID before and after the intervention.

| Intervention | Same run ID | Retained S1, S2 and S3 |
| --- | ---: | ---: |
| No second press | 4/4 | 4/4 |
| Second press, Cancel | 4/4 | 4/4 |
| Second press, OK | 0/4 | 0/4 |
| Second press with Start disabled | 4/4 | 4/4 |

The last condition disables one wrapper button locally after the initial launch. It does not alter the released interface. A fresh run returned zero checks in all four accepted resets. These scripted controls isolate the mechanism. Screens do not tell us how many checks any historical agent had before restarting.

## How we identified the prompt

This exploratory analysis followed inspection of the early frames. Each input is a 1280 × 900 PNG checked against the released turn hash. The text patch at (425,47) to (850,94), excluding the upper bounds, exactly matches cell 0 turn 4 within five grayscale levels on all 333 prompt frames. Allowing 399 differing pixels gives the same set. A separate dimmed background and panel check agrees on every frame. This template is specific to the recorded locale and window. We map points by rounding on spans of 1279 and 899. The verifier gives the button bounds and blue pixel test.

The dialog disappears on the next input for all 121 observable OK hits and all three Cancel hits. It remains after all 18 observable misses and 181 invalid replies. Ten responses lack a next frame, including four OK hits. Click locations are evidence of the targeted button. They do not prove every restart occurred.

Run `python3 scripts/audit_restart.py` to join the public measurements to the original turns, reproduce both clock intervals and check the controls. Each action string uses B for nearly blank, S for Start, A for OK, C for Cancel, X for a miss on a prompt, I for an invalid response on a prompt and a dot for other turns. Each evidence entry holds the patch mismatch count, two red-channel samples and blue pixel count.

With authorized local screenshots and Pillow, run `python3 scripts/audit_restart.py PAIRED CONTROLS out.json` to remeasure. To generate controls on a dedicated 1280 × 900 display with the local EDS bridge, Playwright and Chrome available, set CHROME_BIN and run `node scripts/eds_restart.cjs CONTROLS PORT 1`, then repeat with block 2. Keep local records and screenshots private.
