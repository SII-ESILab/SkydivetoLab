# Trial protocol

A trial names the task, upstream version, interface, operator, model, seed, budget, elapsed wall time, simulated time and human interventions. Keep original recordings and exported JSON alongside the report.

## Trial kinds

| Kind | Meaning |
| --- | --- |
| `reference_controller` | A predefined controller sequence used to validate the environment |
| `developer_browser` | Developer-operated or DOM-assisted browser QA |
| `human_screen` | A human operating the visible interface |
| `agent_screen` | A named autonomous agent acting through screenshots and ordinary mouse/keyboard input |
| `official_skydive` | A run through the official Skydive desktop client; record available application/model identifiers |

These kinds must not be combined in one success-rate column. A single reference success is an integration check, not an estimate of agent performance.

## Screen-only procedure

1. Start a new run with the declared seed. Give the operator only the visible task instruction and interface.
2. Record the screen and elapsed wall time from first observation through submission. Keep task and model budgets explicit.
3. For a screen-only trial, exclude console access, source inspection, direct API calls, DOM inspection and access to hidden state. Developer QA may use these tools, but must be labeled `developer_browser`.
4. Record every human correction, restart and failed attempt. Report attempts as well as successes.
5. Submit through the interface. Export the JSON and preserve the original file before adding any annotation.
6. Replay the record with the appropriate verifier. Keep stdout, exit status and any mismatch.

AutoBio exposes high-level robot skills. Report this interface level alongside any score. Its task checker is the original upstream predicate; it does not measure every visual detail or motion quality.

## Record metadata

The native export initially uses `unassigned` operator/trial fields. Copy the export and annotate metadata with the actual operator, trial kind and assistance. Do not change the action history, seed, grader result or source hash. Browser exports similarly need the operator and assistance identified before being published as a measured trial.

A report should include: project/task, trial kind, actual agent/model/version, platform, interface level, seed list, per-run outcome, action budget, wall seconds, simulated seconds, interventions, record path, video path, verifier result and known limitations.

Current instrument and robot-port exports encode `trial_kind` as `development`, `agent_trial` or `human_trial`. Fixed controller references are `development` with an explicit controller operator and assistance. `official_skydive` is a legacy client-provenance flag, not the trial kind: it remains false for the unofficial Freefall client even when `service` is `OpenAI Skydive`. Record `client`, `client_version`, `service` and the model identifier when exposed. Never invent a missing model ID.

The first scientific Skydive-service record preserves the original export privately and adds public evaluation notes, the goal prompt, anonymized command timestamps and trace hashes in a separate `evaluation` field. The action history and checker output are unchanged. Its wall clock starts at environment reset; setup time is included and explicitly labeled. New robot-port records additionally record first-action time and active-control duration.
