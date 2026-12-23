# Does it help to align the tube before lowering?

All 15 failed direct transfers in the [previous camera experiment](GAP_FEEDBACK.md) had reached the commanded lift height. We tested a later correction using the simulator’s tube position. The comparison changes the timing, the information available and the motion. It does not isolate timing from sensing.

[Try both slots and both checks](https://haochengwang23.github.io/SkydivetoLab/results.html#descent-check) · [Recorded trajectories](../dist/research/before-descent-20261220.json)

## What changed

We used 16 new arm starts (2601–2616). Each start has a 400 ms and a 450 ms interruption during premature horizontal motion, followed by the same return to grasp and lift. The source stays at (318, −200) mm. Both routes share the arm initialization and physical state through grip. Moving the destination from (282, 200) to (318, 200) mm changes the horizontal path, including the interrupted portion.

After transport and before lowering, we measure the horizontal distance between the tube body and destination. We chose the 6 mm trigger after inspecting the preceding 32 direct trials. We fixed the 30 mm movement cap and target positions before testing each respective route. Some left-slot outcomes were already known when the right-slot check was designed.

Every condition has a direct run. For offsets over 6 mm, we run two alternatives from reset. One translates the hand by the measured error vector, capped at 30 mm, then lowers. The other holds controls for exactly as many steps before lowering. The intervention uses a simulator measurement unavailable to the screen agents. Both branches preserve the original native grader. For unflagged conditions all policies use the same direct run.

## Results

| Slot and delay | Flags | Direct | Equal pause | Align | Gained vs direct | Lost vs direct |
|---|---:|---:|---:|---:|---:|---:|
| Left, 400 ms | 4 | 11/16 | 11/16 | 13/16 | 2 | 0 |
| Left, 450 ms | 8 | 7/16 | 7/16 | 10/16 | 3 | 0 |
| Right, 400 ms | 10 | 6/16 | 6/16 | 14/16 | 8 | 0 |
| Right, 450 ms | 15 | 2/16 | 1/16 | 5/16 | 3 | 0 |

The left slot gained five placements across four starts. The right gained eleven across ten starts. Both slots reuse the same starts. These 64 matched conditions produced 138 simulated trajectories, including 37 moves and 37 pauses. The movements added 7.622 simulated seconds in total for the left slot and 16.264 for the right.

Alignment reduced the measured distance on all 37 interventions. That did not guarantee insertion. For example, on start 2604 at 400 ms over the left slot, the offset fell from 19.8 to 0.6 mm, yet all three branches failed. At right, only five of sixteen trials passed after alignment at 450 ms.

### When the score is read

We use the submitted score. With no further action, after one simulated second two right-slot outcomes changed from fail to pass. At start 2602 and 450 ms the direct tube height fell from 853.90 to 829.89 mm. At start 2611 and 400 ms the aligned tube fell from 836.45 to 829.78 mm. The hand was clear in both. Right-slot counts then become 9 direct, 7 pause and 20 aligned. The net difference remains eleven.

## Checks

The public verifier checks physical prefixes within each condition, matched arms and gripped states across routes, time matching, the native position predicate and both endpoints. The grader requires horizontal error below 15 mm and body height strictly between 829 and 831 mm.

    python3 scripts/verify_before_descent.py

To repeat locally, use the same AutoBio setup and MuJoCo 3.3.0, with separate empty output directories.

    export MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python3 scripts/replay_before_descent.py /tmp/rack-left left
    python3 scripts/replay_before_descent.py /tmp/rack-right right
    python3 scripts/verify_before_descent.py /tmp/rack-left /tmp/rack-right
