# Matched agent-system study — 19 December 2026

This study compares complete agent systems over four original instrument workflows with visible tutorial hints, fresh 1280×900 sessions and a 180-second trial budget. It is not an isolated backbone comparison or inference-speed ranking.

| Workflow | Skydive | CLI requested Terra | CLI requested Sol |
| --- | --- | --- | --- |
| EDS point | 3/3 | 3/3 | 3/3 |
| EDS Area composite | 3/3 | 3/3 | 3/3 |
| SEM acquisition | 0/3 | 1/2; 1 infra | 3/3 |
| XRD acquisition | 0/3 | 0/1; 2 infra | 0/3 |

Fractions are passed/scored, excluding unknown infrastructure outcomes. All actual attempts are retained. Confidence intervals, submitted-time sample counts and exact records appear in [the comparison snapshot](../../dist/research/model-comparison.json). Small deterministic repetitions test execution consistency, not unseen-scene generalization.

## Frozen conditions and coverage

- [Skydive plan](comparison-20261219-screen-v1.json): 12/12 attempted.
- [Original CLI matrix](codex-session-comparison-20261219-v2.json): 24 planned, 14 attempted, 5 infrastructure errors, 9 scored, 10 unattempted suspended Luna cells. The matrix remains incomplete.
- [Explicit closure audit](codex-session-comparison-20261219-v2-closure.json): both attempted Luna cells returned upstream HTTP 429, including a second task after cooldown. Remaining Luna cells were suspended; no whole-trial retries. Terra has one storage error and two per-request timeouts, all unknown outcomes.
- [Sol supplement](codex-session-sol-supplement-20261219-v1.json): 12/12 attempted and scored, frozen after a public-image availability calibration and before its task trials. The supplement is availability-driven; it is not silently substituted into the original matrix.

The CLI uses the official Codex v0.144.1 app-server with an existing login and one ephemeral conversation per attempt. The pixel-only JSON-v2 policy can click, drag, scroll, type, press keys or wait. The policy receives no DOM or grader state. Shell, web, plugins and application tools are disabled; unexpected tool/approval requests abort. Limits are 40 policy calls, 40 seconds per call, low reasoning; an output-token cap is unavailable. Requested `gpt-5.6-terra` / `gpt-5.6-sol` / `gpt-5.6-luna` identifiers are not independently verified internal model identities. Hidden CLI HTTP retries are not counted as policy calls. Returned usage is not assumed to equal complete billed usage.

The systems differ in service, client and inference interface. Infrastructure failures can depend on service/task behavior: completion rates are conditional on obtaining an evaluable outcome, and Wilson intervals do not correct missingness selection. Submitted-time medians include failed submissions but do not replace missing submissions. Protocol-v1 exploratory runs and public-image calibrations are excluded.

## Audit and regeneration

Original private evidence is retained; public exports contain reviewed task records and whitelisted numerical telemetry, without browser profiles, credentials, policy text or account/server traces. `collect_model_results.py` checks the frozen matrix, runner hash, duplicate cells, manifest/record agreement and explicit suspension coverage. Publication never converts unknown infrastructure outcomes to false.

```bash
python scripts/collect_model_results.py --cohort codex-session-comparison-20261219-v2 --closure docs/evaluation/codex-session-comparison-20261219-v2-closure.json --publish
python scripts/collect_model_results.py --cohort codex-session-sol-supplement-20261219-v1 --publish
python scripts/build_model_comparison.py
```

Collection requires private raw evidence; public plotting can be rerun from the reviewed snapshots included in the release. The EDS task-definition and SEM state/check audits remain separate. Static notes are an exploratory method baseline, not a ScienceCUA reproduction. API-backed comparisons and faithful resource-to-skill transfer remain future work pending funded API access.
