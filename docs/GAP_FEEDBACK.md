# Which failures can a second movement fix?

After gripping the tube we start moving across the rack too early, then return the hand to the grasp position. From that point we test three continuations. We lift immediately, move another 3 mm in the direction opposite the premature motion, or wait for the duration of that extra movement. Every continuation attempts the rest of the transfer, including release, withdrawal and submission. We also check the tube one simulated second later. This is a scripted simulation on one route.

## What can the controller observe?

The simulator reports the separation between the cap and body origins. At the end of the return, a 4 mm threshold classified all 32 earlier centered trials correctly. We selected the threshold after seeing those trials. Its performance fell on fresh starts. Both pads still touched the cap at all 48 new decision points.

To test what a camera might reveal we rendered the earlier grip and return states again and checked the positions, velocities and controls against the originals. We resized both frames to 696 × 522. We subtracted the RGB channels at grip from the channels at return, compared the signed differences by summed squared distance and took a majority vote among the three closest training trials. Ties in distance follow start then delay. Training uses only center trials from starts 2101–08 and 2201–08. The screen camera matches the robot view. A second diagnostic camera faces the source slot and is unavailable to the agents. Comparing only the final images produced the same aggregate counts for each view.

## Predictions and decisions

We evaluate the same 24 fresh starts at both 400 and 450 ms. Starts 2301–08 give 16 matched cases and starts 2401–16 give another 32. Each case has three runs sharing a physical prefix, with equal extra duration for the move and pause. No submission outcome changes during the final second. The image comparison is retrospective. Physical outcomes had already been inspected when the image rules were fixed. No language model was called in this study.

|When to intervene|Flags|Failures flagged / 18|Gained|Lost|Pass if moved / 48|Pass if paused / 48|Total extra seconds|
|---|---:|---:|---:|---:|---:|---:|---:|
|Never|0|0|0|0|30|30|0|
|Always|48|18|5|1|34|29|17.328|
|Simulator gap|19|15|2|1|31|27|6.972|
|Screen change|13|11|2|1|31|28|4.790|
|Slot change|15|13|2|1|31|28|5.518|
|Known failure of immediate lift|18|18|5|0|35|33|6.586|

The last row requires knowing the outcome in advance. It bounds the gain available from this extra move. Thirteen failures persist under all three continuations. Even a pause rescues all three failures missed by the gap rule. Training and test starts are disjoint, but each start contributes twice. The 144 runs represent 48 matched cases.

## Reproduction

Run these checks with Python from the repository root. The public records contain measurements, state digests, image digests and distances. The checks recompute decisions from distances without private images.

    python3 scripts/verify_gap_feedback.py
    python3 scripts/verify_visible.py

With the AutoBio setup and MuJoCo 3.3.0, run the following to regenerate the branches and images locally. Use empty output directories. The renderer checks physical digests against the published trajectories. Rendering can differ between systems.

    export MUJOCO_GL=egl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python3 scripts/replay_gap_feedback.py /tmp/rack-first 2301
    python3 scripts/replay_gap_feedback.py /tmp/rack-second 2401
    python3 scripts/verify_gap_feedback.py /tmp/rack-first /tmp/rack-second
    python3 scripts/render_feedback.py /tmp/rack-images
    python3 scripts/verify_visible.py /tmp/rack-images

[Branch measurements](../dist/research/gap-feedback-20261220.json) · [Image distances and decisions](../dist/research/visible-feedback-20261220.json)

## Prospective validation on 16 additional starts

The first run from reset at each start (2501 through 2516) and delay uses the frozen screen rule at the end of the return. Only the two images enter the decision. Before applying the command, the runner records the RGB digests, all distances and the selected branch. It completes the trajectory, then replays the alternative and a matched pause from reset. The classifier uses the original 32 training observations. No parameters change. The branch order gives priority to the online decision. The study uses the same route as before.

Across 32 paired conditions, the online controller triggered 14 moves and passed 17 placements. Direct lift passed 17 and always moving passed 18. The online rule gained 2 and lost 2 against direct lift. Waiting on the same flags passed 16. Total extra motion time was 5.166 seconds compared with 11.618 seconds for always moving. The final one-second check changed 0 of 96 outcomes. The two delays per start are paired observations. No new model inference enters this comparison.

The [measurements](../dist/research/prospective-20261220.json) list the chosen trajectory first in every triplet. Run the public check or regenerate locally using the images from the earlier recipe.

    python3 scripts/verify_prospective.py
    python3 scripts/replay_prospective.py /tmp/rack-online /tmp/rack-images
    python3 scripts/verify_prospective.py /tmp/rack-online

Rendering note. Repeating the image generation for start 2416 at 450 ms preserved the physical digests. The two screen images differed by one intensity level in 3 and 50 channel entries. The three nearest observations stayed the same. The public runner checks images against their own render records, verifies the original physical digests and reports how many training frame digests differ. An exact replay of the decisions is available from the stored distances.
