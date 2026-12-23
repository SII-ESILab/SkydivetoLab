# Task metrics

The first results page compares tasks. It does not require multiple model providers.

| Metric | Definition |
| --- | --- |
| Completion | All selected required upstream subtask checks passed |
| Success rate | Completed attempts / all submitted attempts in the group; always show sample count |
| Steps complete | Mean of each attempt's passed required checks / required checks |
| Wall time | Seconds from pressing Start to receiving the submitted checker output, including loading, waits and thinking |
| Clicks | Trusted browser `click` events inside the instrument iframe |
| Keydowns | Trusted browser `keydown` events inside the instrument iframe |
| Input events | All logged click, pointerup, change and keydown events; not agent decisions |
| Model calls | Number of actual calls in the optional model call log |
| Model latency | Median logged call latency, when every call supplies it |
| Tokens | Provider-reported input/output tokens, when every call supplies them |

`npm run report -- run1.json run2.json` emits per-run metrics and groups. The browser results page uses the same implementation. Groups keep task ID, upstream commit, operator, trial kind, official Skydive flag and assistance separate. Time summaries include failed attempts and also emit a separate successful-attempt median. Do not rank times across different tasks as agent speed.

## Existing records

The four published LabOSBench records are developer checks: EDS point analysis, SEM preparation, XRD preparation and an empty XRD attempt proving the checker resets. They include DOM-assisted development and source context. Their wall times include unrelated development pauses. They establish that these workbench paths function; they are not official Skydive trials or model comparisons.

The instrument frontend supplies the checker report. Records are browser-reported, not independently replay-verified. AutoBio reference-controller and optical sandbox records have different schemas and verification paths; they are not silently merged into this table.

## Add a run

1. Select an instrument task. Set operator, run type (`development`, `agent_trial`, `human_trial`) and assistance before Start.
2. Operate and submit. Export the original JSON. Keep failed attempts too.
3. Open `benchmark.html` and import one or more files. Imports stay in memory in that browser tab. Reload restores only the published set. Export the summary to retain the comparison.
4. To publish a record, copy the reviewed original JSON into `dist/records/` and add its relative URL to `dist/records/index.json`.

The default instrument export has `metadata.official_skydive: false`. Only set this true in an annotated copy when a run through the official Skydive desktop client has been recorded. A Freefall trial keeps this false and records service and client separately. Preserve the original export and record the application/model version and recording location. Do not relabel developer runs.

## Optional model log

An operator harness can append telemetry to an annotated copy of the exported run. Leave unmeasured fields absent. Do not infer model calls from browser events or estimate token counts from time.

```json
{
  "telemetry": {
    "model_calls": [
      {"latency_s": 1.24, "input_tokens": 1200, "output_tokens": 80}
    ]
  }
}
```

This is a format example, not measured data. Real telemetry should retain the provider/model/version and raw call log outside the public record if it contains sensitive prompts. API cost can be added after the provider, usage and applicable pricing are known; this release does not invent a cost estimate.

## References

[OSWorld-Human](https://github.com/WukLab/osworld-human) is an efficiency-focused computer-use benchmark. [RoboDive](https://github.com/OpenDCAI/Robodive) publishes task success and execution-time comparisons alongside demonstrations. These inform our choice of simple metrics; SkydivetoLab does not reproduce their reported results.

## Robot task records

Task ports export `skydive-lab.task-port.v1` with the task source revision, local scene and controller hashes, control mode, assistance, seed, actions, checks, simulation time and sealed result. Direction mode and skill mode remain separate groups. Robot commands exclude Submit; they are not automatically counted as browser clicks. Public service traces may separately support actual mouse-input counts.

Robot wall time starts at environment reset and freezes at Submit, including setup and pauses. New records additionally expose `first_action_at_wall_s` and `active_wall_s`; active control includes the waits and decisions between the first command and Submit. The first Skydive-service trial reports 45.28 seconds reset-to-submit, including browser/client startup, four robot commands and one Submit click. No reaction or inference latency is claimed.

The original AutoBio dual-arm pipetting and thermal-cycler reference records retain their native schema and graders and are available alongside the videos; they are not silently converted into instrument/robot-port metrics.

The direction-controlled Skydive trial reports 121.97 seconds reset-to-submit, 116.262 seconds active control and 68 Cartesian/gripper commands. It is a separate interface group from the skill-button trial. The client service trace contains 77 requested clicks; these include step selectors and clicks that did not lead to a robot action, and are kept in the evaluation annotation rather than conflated with instrument browser event counts.

Native AutoBio agent records with a run identifier and declared agent-trial metadata are now supported as `autobio-native`, using the original overall checker as one required check. Reference exports without identifiers remain outside this dashboard. The pipette trial has eight robot commands and14.23 simulated seconds. Because task wall time was not recorded, its wall-time median is null rather than zero or client-session duration.

## Prospective evaluation update

`dist/research/results.json` includes all prospective attempts and separate infrastructure failures. Repetitions, static-note guidance, logging versions and cohort are explicit. `cross-document-v2` retains trusted input events across embedded-page reloads; the final upstream checker is not merged across resets. Legacy EDS map click counts reset on reload and are treated as missing in the research table. An explicitly annotated `attempt_status: unsubmitted` native agent record counts as a failure with no invented completion wall time. See [the exact conditions and budgets](EVALUATION_20261218.md).


## Independent browser simulations

`skydive-lab/run-v1` records are replayed using the original engine. Supplied verification flags are not trusted. Engine hash, task revision, cohort, requested model and assistance stay separate; different seeds form repeated instances within a group. Final concentration errors and per-well volumes are scientific quantities in this simulation, not physical-assay accuracy. Simulator actions, simulated time, policy requests and client elapsed time are distinct. An explicit manifest-linked unsubmitted attempt is unsuccessful and has no submission time; an infrastructure error has unknown outcome. Current public browser comparison uses 360 s / 80 requests and must not be pooled with the 180-s instrument comparison. See [the task-scope audit](evaluation/BROWSER_TASK_SCOPE_AUDIT.md) for dilution-route and historical-reading limits.
