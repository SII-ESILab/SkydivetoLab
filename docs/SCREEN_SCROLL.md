# Can the instrument return without a restart?

After a long scroll, two agents saw a gray EDS panel and pressed Start again. We replayed their actions up to that press. **Scrolling up restored both views. Waiting for the same period restored only the Area spectrum.** Neither action increased the number of checks on submission.

## What was visible?

We reviewed all 134 [restart prompt](SCREEN_RESTART.md) onsets. In 76 cases the agent pressed Start at its first observation after a launch or confirmation. The other 58 had at least one intervening response. Of these, 53 included a click within the approximate initial frame bounds. This position test ignores scrolling and overlays. It does not establish what the click reached or why the agent chose to restart.

Six prompts followed a view whose central region matched the gray background. We found these frames by comparing a fixed 1130 × 400 grayscale crop at (60, 370) against cell 9 turn 8. This exploratory rule allows fewer than 1% of pixels to differ by more than three levels. The largest accepted difference count was 442 pixels and the smallest rejected count was 23,502. The test measures a background match. It cannot identify a unique cause or detect every partially obscured view.

| EDS observations | Count |
| --- | ---: |
| Matched views | 50 of 695 |
| Point / Area | 43 / 7 |
| Consecutive stretches / runs affected | 20 / 11 |
| Responses on those views | 21 waits, 21 scrolls, 8 clicks |
| Reported usage | 103,678 tokens, 79.894 request seconds |

These are distinct from the nearly uniform [opening frames](SCREEN_STARTUP.md). The page heading and the Start button were still visible above the instrument in both selected cases.

## Controls on the last segment

We took all five submitted runs with an observed confirmation and replayed the segment from the last launch through the action before the final replacement. Each block used a fresh browser per case. We kept the original click points, wheel directions and counts, and explicit waits. We replaced variable inference time with fixed rendering waits. We submitted the local state instead of restarting. This is a scripted diagnostic. All original grades stand.

In two of the five cases the central patch matched the gray background just before the replacement. Each replay moved the document inside the instrument frame down by 681 pixels. The local frame began five pixels higher than the archived one. After this alignment each gray patch differed from its archive by at most 201 pixels above the tolerance.

| Last action | Point, GLM cell 32 | Area, DeepSeek cell 9 |
| --- | --- | --- |
| Stop at the replayed state | Gray in 2/2 | Gray in 2/2 |
| Wait 1.88 s | Gray in 2/2 | Spectrum visible in 2/2 |
| Scroll up 16 ticks | Micrograph visible in 2/2 | Spectrum visible in 2/2 |
| Omit earlier wheel actions | Click reaches a logo, no submission in 2/2 | Panel visible in 2/2 |

After reversal we measured zero document scroll in both cases. In Point, 20 of 35 sampled locations reached the micrograph canvas. Waiting left the offset at 681. Area changed to the spectrum layout during the delay, bringing the offset down to 55 without a wheel event. We added this time control after seeing the layout change. The delay matches 16 × 80 ms plus a 600 ms rendering pause. It does not account for process overhead. The saved Point submissions in these cases passed only S1. The Area submissions passed no checks.

## Reproduction and limits

There were five unscored setup visits. We ran nine branches twice in reverse order, then added two waits per block across the two cases, for 22 branches. The first attempt at omitting the Point scrolls lost its instrument frame after the turn 9 click. We kept the partial log privately, added target and exit logging and repeated that incomplete branch. Both logged exits hit the same logo. We verified all 20 other submissions by matching the saved record hashes.

The remaining three segments involved EDS Area (8), SEM (10) and XRD (12). Their aligned central regions differed from the historical inputs by approximately 6%, 43% and 4%, respectively. The SEM browser also reported a slider initialization error in each block. These are unmatched reconstructions. We do not estimate lost historical credit for any of the five runs.

Run `python3 scripts/audit_scroll.py` to verify the released measurements against paired trace hashes and recompute the counts. The private source images are not redistributed. The reported screen signature uses a fixed locale and 1280 × 900 display.

For local reproduction generate a plan with `python3 scripts/audit_scroll.py plan.json`. With the installed local simulator bridge and Playwright, use a dedicated 1280 × 900 X display and set CHROME_BIN, XDOTOOL and XDLIB for your installation. The script sends pointer events to that display. Use an isolated display with no other apps. Run `node scripts/replay_scroll.cjs RUNS PORT 1 plan.json` and then block 2 in the same empty-at-start output directory. With authorized captures and Pillow, remeasure via `python3 scripts/audit_scroll.py PAIRED RUNS out.json`. Timings and outcomes can depend on the installed browser and rendering speed.
