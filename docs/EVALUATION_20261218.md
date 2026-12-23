# Prospective evaluation: December 18, 2026

> December 19 correction: this document preserves the historical December 18 batch and counts. All seven old `eds-maps` attempts are now audit-only because their task definition mixed incompatible UI branches and the upstream Composite event was misclassified. They are excluded from model-success comparisons. See [the EDS audit](evaluation/EDS_AUDIT_20261219.md). The corrected `eds-area-maps` task has a new ID and declared adapter check; the analysis includes a separate 12-attempt cohort, bringing retained Skydive attempts to 50. The current website snapshot contains the updated validity annotations and denominators.

This update extends the first release with original AutoBio tube rack transfer, repeated instrument trials, and a static procedural-note ablation. All new attempts are preserved, including unsuccessful submissions and one unsubmitted robot attempt. The JSON snapshot at `dist/research/results.json` is the source for the website table. Historical selected successful demos remain a separate cohort.

## Conditions

- OpenAI Skydive service through unofficial Freefall v0.4.2; internal model ID is unavailable.
- Fresh isolated 1280×900 Xvfb display and Chrome profile per attempt. The agent receives screenshots and ordinary mouse/keyboard input. Evaluator APIs are not exposed as agent tools.
- Original LabOSBench revision `1ce7e1bf49f8947d2b91142e573ce6ca653aea63`, visible tutorial hints, unchanged selected subtask checks. Deterministic instrument scenes; repetition numbers are not random scene seeds.
- Goal-only budgets: EDS point 90 s; EDS maps 120 s; SEM/XRD preparation 180 s; full SEM/XRD acquisition 240 s. Guided conditions use the same budgets as their corresponding goal-only tasks.
- Static notes are in `docs/evaluation/guidance/`, frozen before their batch and hashed in attempt manifests. They were written after inspecting the initial goal-only failures: this is an exploratory, task-aware ablation, not a held-out ScienceCUA reproduction.
- Tube transfer: unchanged original AutoBio source/checker at `08504213356cbfe9a82bcd33a43cd282945a45df`; expert-derived object-aware stepwise skills. Development seeds 0–4; prespecified evaluation seeds 101–105; 120 s budget each; no human correction.

## Outcomes and denominators

38 actual Skydive attempts: 6 historical selected demos, 27 prospective instrument attempts, and 5 prospective tube-transfer attempts. The instrument total includes one additional EDS mapping diagnostic after fixing event logging. One missing-ffmpeg recorder setup failure happened before the agent was started; it is listed separately and excluded from task-success denominators.

The tube-transfer batch is 4/5 submitted successes. Seed 103 ended after one gripper-opening action without submission and counts as a failure. Its raw observed elapsed time remains in the record, but no Start-to-Submit completion time is invented. The dashboard supports explicitly annotated unsubmitted attempts.

## EDS mapping reset and event logging

The original iframe-local event log resets when the embedded instrument reloads. Six early EDS map exports therefore have zero **retained** clicks and zero final checks even though video shows earlier activity. Upstream episode timestamps immediately before outer Submit corroborate the reload. These final failures are retained; legacy click counts are missing in the research comparison.

The new `cross-document-v2` logger streams trusted input events to the outer workbench and records document-session IDs. A separate diagnostic rerun retained 26 clicks across 3 document sessions, including two clicks on `retake-txt`, while final checks remained cleared. This validates the logging fix without rewriting earlier records or merging success across resets. Different logging versions stay in separate groups.

The frontend checker is browser-reported and can be narrower than the scientific workflow. Tube-transfer checks test horizontal position within 15 mm and height 829–831 mm, not every release or safety condition. Several upstream centrifuge task predicates are constant `True`; those tasks are excluded from scored coverage.

## Reproduce

Set up AutoBio and LabOSBench using `SETUP.md`. Supply an independently authorized compatible Skydive client launcher and its existing account directory; the repository contains no credentials or client runtime.

```bash
python3 scripts/labosbench_bridge.py --port 8791
python3 scripts/run_instrument_trial.py \
  --task eds-point --repeat 1 --budget 90 --port 8791 \
  --display 91 --xvfb /path/to/Xvfb --ffmpeg /path/to/ffmpeg \
  --client-launcher /path/to/launcher.py --codex-home /path/to/account
# Add --runtime-lib only when using privately extracted Xvfb libraries.
# Add --guidance docs/evaluation/guidance/eds.txt for the static-note condition.

.venv/bin/python scripts/run_native_trials.py \
  --seeds 101 102 103 104 105 --display 92 --port 8792 \
  --xvfb /path/to/Xvfb --client-launcher /path/to/launcher.py \
  --codex-home /path/to/account
```

Raw recordings, traces and browser profiles go to ignored `evidence/private/`. Review records before publishing them. `scripts/build_research.py --collect-private` constructs a reviewed public snapshot from completed local attempts; without that flag it only rebuilds paper tables/figures from the existing public snapshot. No raw service traces or authentication are copied.

Robot short previews replay exact recorded commands in physics and omit agent waiting. Full original screen recordings are retained. Frame rate is not agent response or inference rate. The updated report is an internal working draft; author/submission metadata remain to be confirmed.
