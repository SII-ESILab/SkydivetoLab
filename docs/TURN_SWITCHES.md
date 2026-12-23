# When does changing one more button break a transfer?

[Explore every switch](https://haochengwang23.github.io/SkydivetoLab/results.html#turn-switches) · [Check the response histories](DISPATCH_CONFLICTS.md) · [Test for an unreleased tube](https://haochengwang23.github.io/SkydivetoLab/results.html#early-submit)

## Minimum changes in twelve selected histories

We selected every history from the earlier four-rule study that failed by point (XY) and passed by letter (ID). This selects seven transfers and five cap removals with a supplied procedure. Eleven came from the ID condition. The analysis is conditional on that selection. It does not estimate the effect of changing an online policy.

For each valid reply where point and letter would execute different operations, choose one or the other. Hold all other replies fixed, including what the agent said after the simulated path diverges. End on the first dispatched Submit. Without Submit the replay fails. An ID choice costs one switch, even when the switch would be after termination. Such a switch cannot improve the minimum.

The [switch records](../dist/research/switches-20261220.json) contain all successful assignments as lists of turn numbers. The 512 assignments reduce to 373 distinct schedules when identical turn and operation pairs are shared within a history. Of 214 submitted schedules, 70 match earlier records exactly. The 144 new simulations completed without an abort. They include 13 AttributeError and three ValueError events, retained as rejected commands. No new model calls were made.

| Fewest replies switched to ID | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Histories | 3 | 3 | 1 | 2 | 1 | 0 | 2 |

Both histories requiring seven edits were GLM cap removals with the procedure. The 22 winning assignments are correlated alternatives on the same histories and have no sampling weights.

## An extra correction removes Release

In GLM transfer 09 on seed 211, the switches on turns 2, 3, 4, 5 and 8 suffice. Turn 6 points to Approach and names Release. Turn 7 points to Release and names Withdraw. Changing just turn 7 removes the only Release. This was the only switch from success to failure when adding one letter to a winning set.

We froze all other operations and crossed these two choices in the original scene plus 212 and 1601–1608. These are paired command replays. Renders show scene 211 after turn 7. The score comes from Submit on turn 8.

| Turn 6 ↓ / Turn 7 → | Release (XY) | Withdraw (ID) |
| --- | ---: | ---: |
| Approach (XY) | [10/10](../dist/research/glm-09-00.png) | [0/10](../dist/research/glm-09-01.png) |
| Release (ID) | [10/10](../dist/research/glm-09-10.png) | [10/10](../dist/research/glm-09-11.png) |

With Approach followed by Withdraw, both pads still touched the cap at submission. The tube rose 99.43–99.59 mm during turn 7. All 40 [position checks](../dist/research/withdrawal-20261220.json) agreed with their values a simulated second later. The image and menu were never sent to a model in this follow-up.

## A pass before release

The [submission test](../dist/research/early-submit-20261220.json) starts the same transfer through Lower under three protocols on each of 12 additional seeds (1701–1712). Submission happens immediately, after holding the grip for 400 ms or after releasing for 400 ms. The simulator checks horizontal error and height. Holding the tube does not itself block the position check.

We kept the submitted result and waited one simulated second. Then we applied the standard 100 mm vertical withdrawal trajectory to the tool directly, keeping the gripper command unchanged. We defined carried tubes as those rising over 50 mm from the end of the hold. The recorded state hashes match through Lower within each seed.

| Before submission | Pass | Both pads touching at submission | Carried | Position check after withdrawal |
| --- | ---: | ---: | ---: | ---: |
| No delay | 12/12 | 12/12 | 12/12 | 0/12 |
| Hold | 12/12 | 12/12 | 12/12 | 0/12 |
| Release | 12/12 | 0/12 | 0/12 | 12/12 |

The tube rose 99.69–99.76 mm in the closed grips. The magnitude of vertical motion stayed below 0.01 mm with open grips. The control establishes a limitation of this check on scripted paths. It does not imply that 24 model trials ended with a closed grip.

## Reproduction

Run these offline checks from the repository root with the Python standard library.

```sh
python3 scripts/verify_mismatch.py
python3 scripts/verify_subsets.py
python3 scripts/verify_withdrawal.py
python3 scripts/verify_early_submit.py
```

To repeat the new simulations, use the original AutoBio environment with MuJoCo and Pillow. A full run takes 220 local simulations including the four instrumented repetitions on the original scene. None require a model key. The commands below write to fresh output directories.

```sh
out=$(mktemp -d)
export MUJOCO_GL=egl
python3 scripts/replay_subsets.py "$out/switches/runs"
python3 scripts/replay_withdrawal.py "$out/withdrawal"
python3 scripts/replay_early_submit.py "$out/grip"
```

The withdrawal script checks scene 211 against the published switch archive. All verification scripts default to published records. To verify a new run without replacing the public files, import the functions in a separate Python process and pass the directory containing that experiment's JSON files to `verify_subsets.load_simulations`. The three verification functions are `verify_subsets.audit`, `verify_withdrawal.check` and `verify_early_submit.verify`.
