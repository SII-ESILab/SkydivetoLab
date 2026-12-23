# Scientific browser-experiment evaluation

These three locally authored simulations are independent tasks inspired by public laboratory demonstrations; they are not the original LabDojo environment or evaluator. The browser engine is unchanged. The interface shows the objective, reader range/equation, liquid volumes, mixing state, reader status, measurements and operation receipts. Hidden sample concentration and analyte mass are excluded from pre-submission observations. The engine supports deterministic replay with exact receipt, step, simulated-time and final-result matching.

- **Quantify:** estimate original S1 concentration within 3%, with at least one valid measurement. Starting concentration is above the reader range; dilution is needed for a valid measurement.
- **Dilution:** finish A1/A2/A3 at 40/20/10 µM within 3%; each must contain at least 100 µL, be mixed and have a valid reading. Transfers conserve volume and analyte.
- **Recovery:** estimate original concentration within 3% after restoring the reader. Odd seeds start with a lid interlock; even seeds require calibration. Both fault types are included in the plan.

The receiver independently replays submitted records. It retains failed submissions and rejects altered outcomes/receipts, wrong task/seed, cross-origin input and replacement after submission. Operator/type/cohort metadata come from the receiver configuration. It serves only public site assets; raw output files are not exposed through HTTP. This is an integrity check on the simulator's rules, not validation of a real physical assay or an adversarially secure remote evaluation.

The browser runner uses the same screenshot/action protocol and persistent official CLI interface as the instrument comparison. The policy sees screenshots and its own action history only, with no DOM, file, shell or grader access. Evaluation mode disables seed/task/reset controls and uses an isolated profile. All attempts, original recordings, traces and raw receiver exports remain private until reviewed. The receiver's auto-start means client elapsed time includes page setup; the runner separately records policy-loop wall time. Client UI elapsed time is measured by the UI, not independently certified by replay.

Initial evaluation is a separate frozen cohort: three tasks × two requested CLI model identifiers × seeds 301–303. Repetition IDs map to those seeds. Each cell gets one fresh attempt, 360 seconds and 80 model requests. No whole-trial retries. Infrastructure errors have unknown outcomes and stop the queue for diagnosis; failed/unsubmitted task attempts remain failures. Task order is fixed and model order alternates across seed/task cells; this is not a randomized trial. Same seeded task instances are matched across models, but neither unseen task generalization nor pure backbone comparison is claimed. Requested CLI identities are not independently verified. Static procedural notes and ScienceCUA are not used.

Development checks before the frozen batch included ordinary UI quantification at seed 901 (submitted 79.95 µM from a visible 0.1599 AU measurement and 10× dilution; actual 79.61 µM, relative error 0.43%, replay verified), receiver positive/negative/tamper controls, and engine tests across 100 quantification seeds plus both recovery faults. The GUI controller used DOM locators for this development control only; the tested policies do not. A transient CDP error occurred after the Measure click had actually applied; the state was inspected before continuing, so no duplicate action was issued. Development controls are not agent trials.


## Evidence export and dashboard verification

The private collector recomputes results by replaying raw receiver exports. The dashboard independently runs that replay again; it does not trust a supplied `verification.success` flag. Laboratory simulator actions, completed model calls, simulator time and client wall time remain distinct. Unknown input/token telemetry remains blank. Unsubmitted attempts require an explicit manifest-linked status, count as unsuccessful, and have no submission time; they do not acquire a fictional final concentration. Different models, cohorts, engine hashes and task revisions remain separate groups, while matched instance seeds form repeated trials within a group.

`publish_browser_results.py` refuses incomplete/active coverage. A separate evaluator review file must bind every actual attempt and original video, plus each scored record, by SHA256, and record inspection of its final screen. Infrastructure outcomes stay null. Only whitelisted scientific record and telemetry fields are copied; no prompt text, browser profile, account metadata or private runtime log is published. Sanitized records are replay-checked through the dashboard before any public writes. This review is performed by the evaluator, not an additional user approval step.

## Scope interpretation after record review

The UI's “Serial dilution” title does not add an unstated procedural requirement:
the objective and engine score dilution endpoints, with no required serial
transfer route. Historical valid readings are not automatically invalidated
when a well changes. A separate [post-hoc scope audit](BROWSER_TASK_SCOPE_AUDIT.md)
retains deterministic development controls and reconstructs the concentration
at actual agents' last valid readings. Original engine rules and scores remain
unchanged. Reports use “dilution targets” to keep this boundary explicit.
