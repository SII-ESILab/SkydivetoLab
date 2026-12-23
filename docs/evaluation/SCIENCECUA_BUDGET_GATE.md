# Bounded ScienceCUA construction adapter

This is construction infrastructure, not a ScienceCUA score or full method reproduction. No paid/external model request was made while developing or testing this gate. The public dataset contains separately collected goal-only and static-notes trials; these construction changes do not add agent trials.

## Controls

`run_sciencecua_construction.py` now prints a plan by default, without loading provider credentials or starting the model runtime. Actual generation requires `--execute` and a usable, operator-funded API. The pinned upstream tracked tree must be clean. The Python executable path preserves its virtual environment rather than resolving its interpreter symlink to the system Python.

The loopback gate holds the real provider key. The child receives an ephemeral local token; inherited environment variables ending in `_API_KEY` are removed. This isolates the normal model transport, but is not an operating-system security boundary against malicious child code.

Every forwarded model POST reserves a slot before sending. The shared limit includes SDK and worker retries; concurrency is one. Provider HTTP errors, redirects, transport failures, incomplete/missing stream terminals and missing/partial usage stop future forwarding. The wrapper stops its owned process group when the gate stops. Provider error bodies, credentials, prompts and generated text are excluded from the gate ledger. Private pipeline logs and generated artifacts remain local.

Defaults are deliberately small construction-smoke settings:

| Control | Default |
| --- | --- |
| Total forwarded POSTs | 12 |
| Request JSON bytes | 131,072 per request, checked after adding output limits |
| Requested output tokens | 2,048 per request |
| Outer pipeline wall timeout | 600 seconds |
| Worker retries | 0 after initial turn |
| Application attempts | 1 |
| Skill induction concurrency | 1 |
| Task / knowledge candidate limits | 2 / 2 |

Only the fixed Responses or Chat Completions creation route and the specified model are accepted. Server-stored previous-response context and hosted tools are disabled. The proxy preserves successful streamed response bytes and reads usage/terminal events alongside them. Chat requests use `max_completion_tokens` and request streamed usage; Responses use `max_output_tokens`. See official [token-counting guidance](https://developers.openai.com/api/docs/guides/token-counting) and [stream lifecycle guidance](https://developers.openai.com/api/docs/guides/streaming-responses).

**These controls are not a dollar cap or an exact input-token cap.** JSON bytes do not measure expanded image/file tokens. Unknown usage stays null; a failed request can still incur usage not returned by the provider. No price, cost or zero-token estimate is invented. Output caps and reduced candidates can truncate construction or alter coverage; resulting artifacts must not be described as the full released method.

## Offline validation

The protocol/security suite includes real loopback HTTP tests for global request exhaustion, concurrent requests, credential isolation, output limits, provider 401/429/302, missing usage, interrupted and successful SSE, and disallowed routes/model/context/tools. A separate toy-child test exercises wrapper environment isolation and a successful local request.

The actual pinned ScienceCUA runtime was also started against a loopback fake Responses provider, with fake credentials only. All development attempts were retained privately:

1. The first attempt failed before any mock request because the old adapter resolved the virtual-environment Python symlink. This was fixed.
2. The next attempt reached the mock provider once. Its 429 stopped forwarding; 12 later local requests were refused. This confirms that worker retry settings alone do not bound all runtime transport retries.
3. After adding prompt termination of the owned runtime when the gate stops, a repeat reached the mock provider once; one later local request was refused before process termination. No external model request or real key was used.

This validates the initial runtime-to-gate transport and stop path. It does **not** establish successful end-to-end Resource-to-Skill generation. Before evaluation, generate and audit actual Skills/References, preserve citations, freeze their hashes, specify retrieval/execution, and disclose construction-budget deviations. Execution-guided evolution remains unverified.

The [library transfer adapter](SCIENCECUA_LIBRARY_TRANSFER.md) enforces a separate artifact acceptance step. In this upstream revision, the construction CLI can return zero even when its stored result is failed or degraded. The wrapper's `status=completed` therefore means process completion only; the freezer also requires the stored result's `outcome=succeeded`, a successful transport ledger, matching run identities, resolved source citations and a hash-bound evaluator review. A successful wrapper exit alone is insufficient.
