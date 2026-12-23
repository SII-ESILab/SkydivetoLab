# Does the worker save enough time to cover a planner?

We paired each augmented session with direct execution by requested client and task seed (repeat for XRD). Across four earlier comparisons, 18 of 24 planned pairs have two submissions. Six pairs lack a submission time and stay out of time summaries. We retain failures that reached Submit. A positive value means the guided run submitted later.

| Addition | Submitted pairs | Slower with addition | Median change | Same first-frame class | Slower in that subset | Median in subset |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calibration note | 6/6 | 4/6 | +49.1 s | 4 | 3/4 | +52.9 s |
| Planner, fixed route | 5/6 | 4/5 | +23.2 s | 3 | 3/3 | +23.2 s |
| Planner, variable route | 3/6 | 3/3 | +61.2 s | 1 | 1/1 | +48.4 s |
| XRD lookup available | 4/6 | 4/4 | +11.7 s | 1 | 1/1 | +51.2 s |

## Two clocks

In the eight complete planner pairs, the median difference in task submission time was +48.5 s. It was +35.8 s in the four pairs with matching first-frame classes. All four took longer. In three of these pairs both first frames were nearly blank. Only the fixed-route Sol pair on seed 602 started with two higher-contrast frames (+23.2 s). This comparison is descriptive. The subsets change the client and seed mix and cannot isolate the effect of startup.

The model request logs measure a separate quantity. In each session we sum recorded request durations by role. Direct runs use a single worker. The planner runs before the first action and after every eight dispatched actions, sharing a 100-request budget with the worker. The eight workers under planning used 14 fewer calls and 164.9 fewer request seconds in aggregate. Planners added 47 calls and 529.5 seconds. That gives a net increase of 33 requests and 364.6 request seconds. Workers alone used less request time in seven pairs. Combined request time rose in seven. In the exception, Terra on seed 602, the worker saved 81.6 seconds while the planner used 62.1.

The task clock and the runner have different origins and may stop at different events. We therefore drop the first request on each side from **summed request durations** for a separate sensitivity check. We do not subtract runner times from submission timestamps. Seven of eight planner pairs still have higher request time, including all four with matching starts. This does not remove the later effects of the first action.

## First observations

The nine source files in `scripts/audit_cli_timing.py` cover 104 distinct historical CLI session trials. Of these, 88 submitted, one stopped without submitting and 15 were interrupted. We exclude separate non-session CLI tests and validation runs. Four sessions left a first screenshot without a first reply.

We applied the [instrument screen check](SCREEN_STARTUP.md) without refitting it. Remove a four-pixel margin and measure grayscale standard deviation on the 0–255 scale. A value at most 8 flags 67 setup captures and 60 first observations. In all 60, one gray level covers over 99.9% of the interior. All 99 available second observations clear the threshold.

Of 100 logged first responses, 10 are plans. The planner sees frame zero before the worker sees a fresh frame. Of the other 90 first responses, workers waited in all 50 cases with a nearly blank input. With higher contrast, they clicked 36 times, scrolled three times and stopped once. We classify the recorded action only. The old scores stand. Six local smoke tests with an offline policy cover calibration, both serial tasks, quantification, dilution and recovery after the browser runner adopted the interior check.

## Verify

Run `python3 scripts/audit_cli_timing.py` from the repository root. It joins measurements in `dist/research/cli-timing-20261220.json` to previously released attempts and checks paired times, calls, missingness, roles and subset counts. First-frame contrast and request durations are derived from private captures and logs. The release includes digests and measurements. Raw images, plans, credentials and response text stay private.
