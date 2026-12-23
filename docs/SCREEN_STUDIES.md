# Screen actions on robot and instrument interfaces

The December 2026 evaluation uses six model identifiers and two API services. Each call gets one current screenshot and action feedback. The task score comes from the simulator or workbench. No model gets the evaluator's state. These tests concern the complete setup, including the action parser, response constraints and service latency.

## Check the released results locally

Run `python3 scripts/verify_screen_studies.py` from this repository. This offline check needs only the Python standard library. It recomputes the model rows, button hits, dispatched actions, reported usage and submitted grades from the exported fields. The original cameras and instruments remain necessary to generate new evidence.

Data are under [dist/research/screen-20261220](../dist/research/screen-20261220). Turn numbers in the extracts start at 1. Cell and PNG numbers start at 0. Hashes refer to the original bytes. The release omits raw provider responses, browser profiles and local configuration.

| File | Unit | Comparison |
| --- | --- | --- |
| api-robots.json | 48 runs | Two tasks, seeds 211 and 212, point or letter dispatch |
| api-procedure.json | 24 runs | Cap removal with the full sequence stated in words |
| api-paired.json | 48 planned slots | Four instrument workflows with a goal or goal plus notes |
| release-controls.json | 10 reference trajectories | Contact at lowering, release and withdrawal |
| study-summary.json | Derived counts | Per-model denominators, requests and outcomes |

## Robots

The model returns a letter and a center point for the same button. The methods share the prompt, require both fields to parse and execute only one. For normalized coordinates multiply x by 1023/1000 and y by 639/1000, then round to the nearest integer with ties to even. The stored button boxes include their boundary pixels. Each run allows 14 decisions and 180 seconds for dispatch. An in-flight skill may finish. Controller skills have privileged pose access. The task tests selection among these operations.

The ID and XY runs have the same seed and button layout. Order alternates. The two histories may diverge. The six models share layouts and each seed also fixes the initial scene. The cap follow-up was added after inspecting interim failures. It gives the solution order without coordinates or button IDs. Match its baseline field to the original cell. The initial menu pixels were verified. Small rendering differences in the camera region are recorded in max_initial_pixel_delta.

In the first four runs the adapter could conflate an execution exception with invalid JSON. This affected cells 0 and 1 after repeated transfer commands. We kept both runs and flagged affected turns. Later runs identify rejected skills separately. The initial plan preserves the earlier hash. For the paired examples, see robot cells 2 and 3, robot cell 34 and procedure cells 2 and 3.

## Instruments

A run allows up to 40 requests or 180 seconds. The instrument screenshot is 1280 by 900. The model sees at most sixteen recent actions or errors. Both prompts allow the original interface hints. The frozen notes are in [research/guidance](../research/guidance). The shared EDS note recommends starting with point analysis, which conflicts with area mapping.

The 48 slots include 44 starts. Nine submitted, 27 stopped without submitting, eight were interrupted and four failed preflight before any request. Only the 36 scored runs enter the pass denominator. Fifteen pairs have both grades. Only two pairs have two submissions. A partial fraction counts passed checks on a submission. It never counts as a completed task unless all required checks pass. None completed. Unknowns remain visible. Three timeouts affected screen capture or input, two contexts lost their runner and three calls ended with transport or response errors.

## Code and scope

`screen_matrix.py`, `robot_binding.py` and `cap_procedure.py` define the runs. `audit_release_contact.py` measures contact during scripted transfers. These live runners use local AutoBio assets, a configured display and provider credentials. They can consume paid quota on another account. The quotas in the saved plans describe this run. For earlier CLI comparisons and Skydive demonstrations, use the separate [evidence archive](https://haochengwang23.github.io/SkydivetoLab/evidence.html).


## EDS target audit

The [audit extract](../dist/research/eds-checks-20261220.json) links all six submitted EDS records to the frozen matrix by cell and record hash. Scores remain as reported. On Area, cells 8, 9 and 35 all earned S6 without clicking Elements of Interest. No submitted Area run displayed the composite. On Point, cells 26 and 32 earned S1 through S3. Cell 26 clicked the disabled Semi-quant before Label. Cell 32 aimed at the enabled control on turn 28 while the tutorial was open. The recorded target was the dialog. Neither clicked Semi-quant after dismissal.

We ran six development controls twice each with trusted browser clicks on the pinned instrument. Both repetitions gave the same checks at submission. These are mechanism tests, not agent trials. No model requests or scores were added.

| Input following mode selection | Check set | Interpretation |
| --- | --- | --- |
| Point, sample, Label, covered Semi-quant, dismiss | S1 S2 S3 | Dialog receives click |
| Same, then click Semi-quant | S1 S2 S3 S4 | Table appears |
| Area, dismiss, click gap between Label and Semi-quant | S6 | Parent contains “Composite” |
| Area, dismiss, Label, click covered Maps, dismiss | S3 S6 | Dialog contains “desired” |
| Area, dismiss, Label, dismiss, Maps, click covered Elements | S3 S5 | This dialog does not trigger S6 |
| Area, dismiss each hint, Label, Maps, Elements, Composite | S3 S5 S6 A1 | Verified rendered output |

The pinned checker matches the substring “si” anywhere in a target’s lowercased text. This explains why a gap or dialog can earn S6. The first triggering click in each historical episode was not instrumented. Do not infer successful filtering from S6 alone. A1 still requires the trusted click and displayed composite.

For a fresh control run install Playwright for Node and Chromium, start the local bridge with EDS installed, then run

```sh
node scripts/eds_controls.cjs /tmp/eds-control-01 8767
```

Use a new local directory per repetition. CHROME_BIN optionally selects the browser binary. The control reads intermediate flags for diagnostics only. All interactions use visible controls. Keep full development records private.

See [coordinate units](COORDINATE_UNITS.md) for the follow-up on 16 matched screens and one new transfer scene.
