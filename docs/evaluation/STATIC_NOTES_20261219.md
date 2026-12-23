# Task-aware static-note supplement — 19 December 2026

This is an exploratory comparison of goal-only instructions and manually authored procedural notes using the same requested Sol identifier, persistent CLI protocol, task revisions, visible hints, viewport and 180-second/40-call budgets. Notes were written after inspecting the baseline failures and task audits, then hashed and frozen before the new six-trial batch. The conditions are sequential, not randomized; the tasks are not unseen. This is not a ScienceCUA reproduction.

| Workflow | Goal-only baseline | Static notes v2 | Baseline median (s) | Notes median (s) |
| --- | --- | --- | --- | --- |
| SEM acquisition | 3/3 | 3/3 | 111.51 | 120.89 |
| XRD acquisition | 0/3 | 3/3 | 89.11 | 99.21 |

All six new attempts submitted and are retained. No infrastructure errors or whole-trial retries occurred. These small deterministic repetitions do not establish a general guidance improvement. Notes explicitly request actual angle-arrow use and waiting for instrument transitions. Different task-aware notes were used in the earlier Skydive preparation study; those are not pooled with this supplement.

- [Frozen plan and guidance hashes](codex-session-static-notes-20261219-v1.json)
- Notes: [SEM](guidance/acquisition-v2/sem-scan.txt), [XRD](guidance/acquisition-v2/xrd-scan.txt)
- [Reviewed six-attempt ledger](../../dist/research/codex-session-static-notes-20261219-v1.json)
- [Comparison snapshot](../../dist/research/method-comparison.json), including Wilson intervals and submitted-time sample counts
- [First XRD trial, original 1× recording](../../dist/media/codex-sol-xrd-notes-r1-1x.mp4) and [recording provenance](../../dist/media/method-recording.json)
- [XRD S4 audit](XRD_S4_AUDIT_20261219.md): completion can latch on a boundary no-op, so a pass does not certify actual angle change or scientific output. The six note-conditioned trials remain actual agent trials, separate from three scripted grader controls.

The primary multi-system comparison retains its original 26 CLI attempts and separate availability caveats. Including this supplement, there are 32 CLI agent attempts, of which 27 have scored outcomes and five have unknown infrastructure outcomes. Ten planned Luna cells remain unrun, never counted as failures. Requested CLI model identities are not independently verified.
