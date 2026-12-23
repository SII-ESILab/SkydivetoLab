# Separate screenshot planner and worker — frozen exploratory study

This study compares a persistent screenshot-to-action worker with the same worker plus a separate, same-model screenshot planner on the existing strict serial-dilution v2 task. It is a project-defined planning baseline, **not ScienceCUA**. No constructed library, native tool or online skill evolution is used.

Two requested CLI identifiers, `gpt-5.6-sol` and `gpt-5.6-terra`, are tested under both conditions at seeds 601, 602 and 603: twelve planned attempts. These names do not independently verify internal model identities. The known task, fixed route and fixed targets are not held-out scenes; seed changes measurement noise only. Both conditions retain their worker conversation. This comparison does not test stateless versus stateful agents.

## Method and shared accounting

The planner receives the visible objective, current screenshot, last sixteen action/error entries and previous operational plan. It returns three short fields: observable state (600 characters), next operations (1,200), and completion checks (600). It has a separate persistent ephemeral conversation, no UI driver and the same disabled native tools and approval boundary as the worker. The worker receives the latest valid plan as labeled task data. Plans remain private; public exports retain only method, call counts and implementation hashes.

One planner request occurs before any UI action and after every eight successfully dispatched UI actions. Mouse moves, waits, keyboard operations and other allowed input actions count toward this interval; these are not laboratory simulator actions. An invalid worker response does not advance the interval. An invalid plan consumes a request, preserves the previous valid plan, and is not retried at that checkpoint. No plan is parsed or executed as an input action. The planner cannot read the evaluator or scientific record.

**Both conditions share a 480-second, 100-policy-request budget**, with at most forty seconds per request, low requested reasoning effort and a 1280×900 viewport. Every planner request costs one request and wall time from this common budget. A planner call can exhaust the remaining budget before another worker action. Both use the same 40-laboratory-action task limit. Output-token and dollar caps are unavailable through this CLI interface; returned usage is not assumed to equal complete billing. Hidden transport retries are not policy requests. Time includes model calls, screenshot capture and UI operation after the agent loop starts; client submission time remains separately recorded.

The earlier six-cell serial cohort used 360 seconds and eighty requests. Its scores remain unchanged; it is not the matched direct baseline here. Changing both prompting and computation allocation prevents attribution to any single component.

## Coverage, outcomes and development

The [master plan](serial-planning-cli-20261219-v1.json) freezes all twelve cells, explicit execution order and hashes of both cohort plans. Order is deterministic, with three direct-first and three planner-first pairs overall; it is not randomized. Each model has three pairs, so order cannot be balanced exactly within each model. The [direct cohort](browser-serial-direct-cli-20261219-v3.json) and [planning cohort](browser-serial-plan-act-cli-20261219-v1.json) bind implementation hashes, budgets and task revision before the formal trials.

Primary success requires visible submission and all existing serial-v2 route, concentration, retained-volume, mixing and fresh-reading checks. No submission is a scored failure. Infrastructure errors have unknown outcomes and stop the queue. No whole-trial retries or success-only selection are allowed. Secondary descriptions use total/planner/worker requests, route/freshness decomposition, and paired submitted time only when both cells have observed submission times. All outcomes and missing pairs must remain visible; no significance, causal or general ranking claim is prespecified.

Development used seed 600, excluded from agent results. One launch failed before inference because of an incorrect local FFmpeg path (zero model requests). The corrected three-request smoke check made one valid planner request and two ordinary worker input actions, then stopped at its declared request cap without submission. It verifies live role/schema/dispatch plumbing, not task success. Offline checks cover output isolation, invalid-plan retention, fixed checkpoints, role/counter tampering and public-export privacy.

The queue defaults to a zero-call plan. Actual execution requires `--run` and explicit official CLI, existing login home, display runtime and FFmpeg paths. It never copies login credentials. A lock and exact-cell scan reject duplicate or active attempts. Each cell rechecks all frozen hashes. Any interruption cleans up the runner's owned sessions and display processes; it does not touch other user processes.

Final publication requires every cell to be finalized, original final frames visually inspected, raw scientific results independently replayed, and SHA-bound evidence reviews accepted by the existing publication gate. No provisional outcome appears as a final leaderboard entry.

## Recorded continuation after an infrastructure stop

The initial queue stopped at Sol/planner seed 601: one reserved planner request timed out at the unchanged forty-second limit, before any completed model response or UI action. Its outcome remains unknown and it is never retried. The original video ending shows the initial interface and a translation popup; that observation does not identify a cause of inference timeout. [Continuation audit 1](serial-planning-continuation-20261219-1.json) binds the original two-attempt prefix, unchanged master plan, manifest hashes and separate continuation-script hash. It permits only the remaining ten untouched cells in their original order and stops again on new infrastructure errors. This is an administrative continuation after the specified stop, not a replacement attempt or increased timeout.

The final figure builder requires exact complete reviewed cohorts and their plan/review/source bindings. Private incomplete previews label unfinished cells and infrastructure unknowns separately. Per-attempt stacked request counts include the planning requests; missing paired submission times remain absent. No provisional figure is a public result.
