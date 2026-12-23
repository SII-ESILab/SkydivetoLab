# Dual-arm cap removal: frozen five-seed evaluation

Original AutoBio task `screw_loosen.py`, pinned commit `08504213356cbfe9a82bcd33a43cd282945a45df`. The local bridge exposes the original expert controller as seven action skills plus Submit. The unscrew action includes the original four rotation/regrasp cycles. The tested agent selects these object-aware skills through screenshots; it does not solve low-level grasp planning or joint control.

Development checks: original expert runs and adapter sequences match simulation duration on seeds 0–2; seeds 0–4 all change the unchanged predicate from false to true. Submitting with the cap still attached after omitting `unscrew_cap` returns false. Normal browser controls also show a failed partial submission.

Frozen plan: [autobio-cap-removal-20261219-v1.json](autobio-cap-removal-20261219-v1.json). Skydive service via unofficial Freefall 0.4.2, goal-only prompt, fresh browser/display per seed, no human corrections, 180-second agent budget, at most 24 skill actions. All five prespecified seeds 101–105 submitted with the unchanged native predicate true. Each used the seven skills and Submit. All attempts are retained, not just the demo.

The predicate is cap/body vertical separation above 0.15 m, cap-finger contact and no nut-bolt contact. Passing does not independently certify tube stabilization, torque or sterility. A real wet-lab protocol is outside this simulation's scope.

The demo uses the first prespecified seed, 101. Its full screen recording is `media/skydive-cap-removal-seed101-1x.mp4`. Its 60-fps camera preview is a deterministic physics replay of the exact logged seed/commands, at 2× simulation speed with agent waiting omitted. The replay reproduces the original 27.262 simulated seconds and native success. Provenance and public source-record digest are in `media/previews.json`. Display frame rate is not agent inference rate.

Public records: `records/prospective-cap-removal-seed101.json` through seed105. Wall time is bridge reset to Submit and includes startup and waiting, distinct from simulation time and the 180-second agent budget. No reaction-latency claim is made.
