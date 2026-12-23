# Resource-to-Skill library transfer adapter

Status, 2026-12-19: the third actual source-format construction produced one reviewed operational Skill and [frozen library v1](libraries/xrd-resource-v1.json). One later known-task development validation read it and submitted 8/9 original XRD interaction checks; this is excluded from any formal method matrix. No numerical full-ScienceCUA result is available. This is a consumer of released Resource-to-Skill artifacts with a locally specified retrieval policy. It does not reproduce execution-guided evolution or the full ScienceCUA method. Hand-written static notes remain a separate baseline.

## Released format and acceptance

The audited [upstream exporter](https://github.com/DeepAutonomy-AI/ScienceCUA/blob/5abfe956dcc7030556896d21f0c3a26442fb0e4b/app/agent_export.py) writes Skills and References as peer entries. Its run root contains `manifest.json` (`codex-agent-entries.v1`), `entries/<name>/SKILL.md`, and `entries/<name>/content.md` for References. The [registry](https://github.com/DeepAutonomy-AI/ScienceCUA/blob/5abfe956dcc7030556896d21f0c3a26442fb0e4b/app/knowledge_components/registry.py) also writes `audit/skills.json` (`v8`) with source citations and evidence hashes. These files are portable artifacts; their existence does not install them into an agent.

`scripts/sciencecua_library.py` accepts an export only after checking:

- The pinned upstream revision, completed construction wrapper, nonempty successful model-request ledger, and stored upstream `outcome=succeeded`. A zero CLI exit code alone is insufficient; failed or degraded results are rejected.
- Matching run identities, export counts and entry identities; at least one procedural Skill; resolved citations to evidence with content hashes; expected relative entry paths and bounded UTF-8 files.
- A separately written evaluator review bound to the construction manifest, stored result, export manifest, audit and source resource by SHA-256. The reviewer must actually inspect source-only construction and separation from evaluation feedback before setting the review flags.

The review JSON fields are `reviewed_by`, `source_only: true`, `no_evaluation_feedback: true`, `approved_for_evaluation: true`, `source_sha256`, `construction_manifest_sha256`, `upstream_result_sha256`, `upstream_manifest_sha256`, and `upstream_audit_sha256`. These assertions and hashes preserve an audit trail; they do not prove semantic correctness or adversarial security. This is an evaluator check, not a request for additional user approval.

The immutable bundle embeds entry text, content hashes, construction provenance, lookup settings and a canonical `library_sha256`. Creating an existing output filename is refused. Native synthetic fixtures and synthetic request ledgers cannot become evaluation libraries. The explicit `--fixture` development path marks the bundle `synthetic_fixture`; real trials reject it.

## Retrieval and execution policy

The new instrument-runner method is `codex-session-resource-library-v1`, with guidance `resource-to-skill-query`. It uses the same screenshot and ordinary input driver as the existing CLI baseline, plus two JSON actions:

```json
{"action":"library_search","text":"alignment slit","kind":"skill"}
{"action":"library_read","entry_id":"ID_FROM_CATALOG","section":"entry","offset":0}
```

`kind` is optional and can be `skill` or `reference`. A Reference also exposes section `content`. The first prompt contains discovery metadata, not all document bodies. Search is deterministic English lexical overlap weighted by inverse document frequency, with entry-ID tie breaking; this is our local retrieval choice, not a verified released ScienceCUA execution policy.

| Bound | Value |
| --- | --- |
| Total lookup attempts per trial, including invalid requests | 12 |
| Search query | 1–256 characters |
| Search results | At most 5 |
| Read chunk | At most 6,000 characters; explicit next offset |
| Initial discovery metadata list | At most 8,000 characters, with truncation disclosed |
| Entry title / description | At most 512 / 1,024 characters |
| Individual exported text file | At most 262,144 bytes |

Each lookup uses a model policy turn and the existing shared trial request and wall budgets. It does not send a mouse or keyboard action. The private trace preserves lookup requests, returned text and document hashes; public summaries contain method/provenance/counts, not private policy text. Documentation is task data and cannot authorize tools or changes to task, grader or budget. The adapter does not execute code from Skills, install Skills, expose the filesystem/DOM, or evolve the library during a trial. It uses the CLI's per-turn structured output hook, documented in the official [app-server reference](https://learn.chatgpt.com/docs/app-server), while retaining native-tool and approval rejection.

These observations include both screenshots and documentation text, so metadata explicitly records `screen_only=false`, the two observation channels, `execution_guided_evolution=false`, and `full_sciencecua_reproduction=false`. The collector requires a separate plan with the exact library hash per task, method and runner/library/backend implementation hashes. Library trials cannot silently enter the old goal-only or static-notes matrices.

## Operator sequence after a usable model API is available

1. Run the [bounded construction adapter](SCIENCECUA_BUDGET_GATE.md) on declared public resources. Its default is a credential-free, zero-call plan; `--execute` is required for actual generation. Keep every construction attempt and disclose reduced candidate and output settings. These controls are not a dollar cap.
2. Inspect the stored pipeline result at `data/runs/<run-id>/result.json` within that construction attempt. Resolve the exported run root from its `skill_registry.output_directory`; inspect the source resource, Skills, References and audit before writing the hash-bound review.
3. Freeze a new library file, using actual artifact paths:

   ```bash
   python3 scripts/sciencecua_library.py \
     --construction /path/to/construction/manifest.json \
     --result /path/to/data/runs/run-id/result.json \
     --export-root /path/to/output/software/run-id \
     --review /path/to/review.json \
     --output /path/to/new-frozen-library.json
   ```

4. Perform declared development validation, then prespecify a **new** cohort with library hash, task revisions, requested model, shared action/wall budgets, implementation hashes and repetitions. Invoke `run_api_trial.py` with `--backend codex-session --library-index /path/to/new-frozen-library.json` and the usual explicit CLI/runtime/task options. Static `--guidance` cannot be combined with the library.
5. Review original recordings and submitted scientific records before publishing a separate comparison. Construction is not an agent attempt. Report lookup counts, construction failures/cost uncertainty and any matching-budget deviations. Tasks already inspected here are not unseen tasks.

## Validation and remaining work

Seven offline library tests cover failed/empty construction, stale evidence bindings, unresolved citations, oversized metadata, path escapes, fixture rejection, bundle mutation, bounded search/read, pointer isolation, and one-request structured-output dispatch. A collector regression checks separate frozen-library provenance and fixture rejection. These tests invoke no model.

A second compatibility rehearsal invoked the **actual pinned upstream exporter** with two synthetic Pydantic candidates (one Skill and one Reference). Its exported files passed freeze/search/read checks, and the bundle was rejected by the real-evaluation loader. This exercised artifact compatibility only: zero external model calls, zero Resource-to-Skill construction runs and zero agent trials. Synthetic content is not a generated ScienceCUA library.

Two actual CLI-adapted construction attempts are now retained but rejected; see [status and source-bound reviews](SCIENCECUA_STATUS.md). The subsequent [category diagnosis and third construction](SCIENCECUA_CATEGORY_DIAGNOSTIC.md) produced the approved operational library; declared development validation is recorded separately. The later separately prespecified component comparison is complete (see below). Execution-guided evolution is unverified. The seven-instruction XRD resource is only a small construction input, not a full software manual or a held-out transfer study.

## Explicit experimental CLI intake

The optional [CLI text/function adaptation](SCIENCECUA_CLI_TRANSPORT.md) uses a distinct construction ledger. The default direct-API intake refuses it. Actual adapted construction additionally requires `--construction-transport official-cli-structured-text-function-adaptation`, all four recorded adapter source hashes matching the reviewed source, binary provenance, complete successful sequential CLI request records, explicit budget/cap disclosures, and an adaptation-aware review (`construction_transport` with that exact identifier and `inference_adaptation_reviewed: true`). Native CLI tools remain disabled. Unknown usage stays unknown; the returned-character limit is after generation and is not an output-token cap. All existing upstream-result, citation, path, source-only and artifact-binding checks still apply. Synthetic CLI runs are rejected even through the development fixture option. Five metadata-boundary tests invoke no model and create no real library. One actual run succeeded structurally but produced irrelevant licensing content; a second had a stopped transport ledger and similar content. Those two artifacts remain rejected. The later third artifact and development execution are reviewed separately; no full-method conclusion follows.


## Completed separate component comparison

The later twelve-cell [frozen XRD query-availability comparison](XRD_RESOURCE_COMPARISON.md) is complete and separately reviewed: nine original 8/9 submissions (S4 missing), three unknown request-timeout outcomes, no whole-trial retries. All nine observed save-time power/configuration proxies are consistent; this is not independent scientific validity. Only one of six query-enabled trials read the Skill body. Construction/source review is distinct from these later agent trials; no full ScienceCUA score or evolution claim follows.
