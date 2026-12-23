# Acquisition checks versus simulator state — December 19

This is a post-hoc audit of the three SEM and three XRD full-acquisition attempts in `comparison-20261219-screen-v1`. Original declared-check scores and records are unchanged. It is not a new evaluation cohort or an independent scientific validity judgment.

## SEM

All three attempts reached the Save Image event but failed one of eleven declared interaction checks. Repetition 1 omitted S9 (AdjustClarity); repetitions 2 and 3 missed S3 (CloseChamber). A saved image and high image-comparison score do not establish procedural completion.

The saved step snapshots distinguish the latter two cases. Repetition 2 has one chamber click, a final `chamber_open: true` and `sample_placed: false`: the trace supports an omitted closure. Repetition 3 has two chamber clicks; its second click changes `chamber_open` from true to false but is still classified as S2 because the button text remains OPEN. Later snapshots show `chamber_open: false` and `sample_placed: true`, with S3 still false. Source inspection corroborates this mechanism: the simulator immediately toggles `chamberOpen`, while the benchmark classifies the chamber click by button text; animation updates the text later. This is a state/event-label disagreement, not evidence that the chamber remained open.

All three final Save snapshots report `ht_on: false`, despite a previously successful S6 click check. Thus aggregate interaction completion and final instrument state are different quantities. The upstream quality score compares a simulator frame against a reference; it does not certify an independently valid SEM acquisition. No final-state success rate is retroactively substituted for the frozen interaction metric.

Public records: `prospective-20261218T175653-sem-scan-r1-57e693.json`, `prospective-20261218T175729-sem-scan-r2-0e855b.json`, `prospective-20261218T175751-sem-scan-r3-c06a3e.json` in `dist/records/`. Upstream source at pinned LabOSBench commit `1ce7e1bf49f8947d2b91142e573ce6ca653aea63`: `static/benchmark_sem.js` (`instrumentChamber`) and `static/simulator/sem_simulator/js/SEM_simulator.js` (chamber click/animation).

## XRD

All three attempts saved a pattern and passed eight of nine declared checks. Each missed S4, the explicit scan-angle adjustment interaction. Valid default angles can permit acquisition without such an adjustment. The frozen score therefore establishes failure to complete the specified interaction trace; it does not by itself establish an invalid diffraction pattern. Keep the original 0/3 complete-check outcome and report the missing-check category alongside it.

## Reporting consequence

Report the declared-check completion rate, missing-step types and these observed state disagreements together. Avoid presenting every incomplete interaction trace as a failed scientific result, or every saved output as a completed protocol. Future final-state or output-quality metrics require their own declared definitions and controls before a new comparison.
