# Serial dilution v2: procedure and measurement state

This is a new locally authored task, `serial`, revision `browser-serial-v2`, engine `0.2.0-serial.1`. It addresses the [scope boundaries found in dilution v1](BROWSER_TASK_SCOPE_AUDIT.md). Recorded trials retain their original engine identifiers. A task registry dispatches each record to its original evaluator; it does not upgrade or rescore old records.

## Visible objective

Start from 80 µM stock. Prepare A1/A2/A3 at 40/20/10 µM, within 3%, retaining at least 100 µL in each well. Allowed transfers are S1→A1, A1→A2, A2→A3 and buffer B0→A1/A2/A3. All three sample-chain links are required; **any other accepted transfer fails the route check**. Rejected invalid actions are atomic and do not count as transfers.

Each final preparation must be mixed and have a valid optical reading after its own last incoming transfer, outgoing transfer or mix. An outgoing transfer invalidates that well's prior reading even if its concentration is unchanged. Activity in another well does not invalidate it. The UI labels historical readings `STALE` and excludes them from the current-reading chart. Repeating a mix invalidates that well's earlier reading; remeasurement can repair freshness. Route violations remain part of the run history.

The recorded task checks are three per-well endpoint/freshness checks plus one route check. Success also requires a ready reader. Retained liquid amount, mass balance, mixing constraints, 300 µL well capacity, the 40 laboratory-action budget and the optical range use the original liquid simulation. Every measurement receipt binds to its well-state revision. Independent replay recomputes state, freshness, route and grading rather than trusting client-provided outcomes or revision fields.

## Validation

`node scripts/validate_serial_task.mjs` retains five fully replayable **scripted development controls** in `dist/research/browser-serial-v2-controls.json`:

| Condition | Expected |
| --- | --- |
| Required chain, correct endpoints, fresh readings | Pass |
| Correct endpoints prepared directly from stock | Fail route |
| A1/A2 measured before withdrawing liquid | Fail freshness |
| A1 mixed again after a reading | Fail freshness |
| A2 final reading omitted | Fail measurement |

These controls call the engine directly: zero model calls, zero browser-policy trials and zero agent results. Unit checks also cover conservation, rejected-action atomicity, tampered receipts, version separation and receiver validation. A separate manual browser integration check exercises the visible controls, stale labels, remeasurement and successful submission; it is not an agent measurement.

## Evaluation boundaries

Future model comparisons use a **new frozen cohort**, not the existing 18-cell v1 cohort. Match requested model, visible objective, UI, wall/request limits and seeds across conditions. Preserve every attempt, including infrastructure failures and unsubmitted runs. Construction or development controls never enter the agent denominator. The task was developed and inspected here, so results are exploratory and cannot be described as unseen generalization.

Seeds vary only the simulated optical noise for this task; they do not vary the target concentrations or route. This is a simple symbolic liquid model without contamination, pipette error, liquid-level effects or independently calibrated measurement uncertainty. Passing certifies the declared simulator checks, not the validity of a physical assay. The registered engine components and their hashes must be preserved with each cohort; no implementation changes are allowed within a frozen batch.

## Completed six-cell snapshot

The evaluated interface is pinned at source commit `01fd44076154a75eadd49581a2236501a5f09c37`; its 16 protocol hashes were verified before export. Sol completes 2/3 scored attempts; Terra completes 2/2 scored attempts plus one unknown request-timeout outcome. All four submissions satisfy endpoint, route and freshness checks (12 target wells). Sol/403 returns `done` on its first policy call with zero lab actions; a Translate popup is visible in that input, without evidence of a causal role. Terra/403 times out on request 28 before the trial wall limit; its outcome is not scored. No cell was retried.

The public state-replay viewer uses only sanitized run JSON. It omits policy waiting and mouse motion and is not an original screen recording. Original recordings remain private pending separate publication privacy review.
