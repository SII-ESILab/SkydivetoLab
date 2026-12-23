# Agent options and speed

Checked on December 16, 2026. The actual Skydive service has now passed skill-button and direction-control scientific trials through the Freefall client. Additional options remain integration candidates.

## Keep the task layer separate

SkydivetoLab supplies scientific interfaces, task prompts, checker output and run records. It currently does not change the agent inference or desktop-control implementation. This makes retaining an upstream agent's speed plausible, but does not establish an actual latency result. Model service, screen capture, network, desktop input and instrument waiting can each affect wall time.

Official OpenAI documentation describes Skydive as observing live screen video and microphone audio in voice mode, with actions possible while the user is speaking: [official guide](https://learn.chatgpt.com/docs/features/skydive).

## Candidates

| Candidate | What the upstream project describes | First-release use |
| --- | --- | --- |
| [colonelpanic8/freefall](https://github.com/colonelpanic8/freefall) | Unofficial Rust client for the actual Skydive WebRTC protocol, with Linux/Windows/Android support. Requires an account with Skydive access; service is undocumented. | Verified v0.4.2 with a private GLIBC 2.35 / PipeWire runtime on Ubuntu 20.04, isolated X11 display and existing signed-in account. Synthetic screen test and a scientific bottle-pickup task both passed against the actual service. |
| [saadkamal/opensky](https://github.com/saadkamal/opensky) | Cross-platform desktop app with several providers; Gemini Live supports ongoing audio and screen updates. Its own timings use different start/end points from official Skydive. | Backup agent if original Skydive access is unavailable; requires a suitable configured provider. |
| [walidboulanouar/freefall](https://github.com/walidboulanouar/freefall) | A separate, same-name project: model-independent planner/decider/executor design, focused on macOS, Linux/Windows previews. | Architecture reference. Its available Linux package did not run on this Ubuntu 20.04 host during the earlier probe. |
| [icodehq/icode-dive](https://github.com/icodehq/icode-dive) | Cross-platform Go/Electron agent with generic model endpoints and local run logs. The documented control loop uses screenshots per step. | Useful for a basic runnable agent, without assuming official realtime speed. |
| [nafisfaysal/OpenSkydive](https://github.com/nafisfaysal/OpenSkydive) | macOS alternative with local models and a label-matching route. Its fast label route and model-planned route have different timing. | Lower priority while no Mac is available. |

Project descriptions above are upstream claims, not our performance validation. Similar names do not mean shared code or equivalent capability. An open client for the real Skydive service still needs service access; open client code does not make the model weights or service open-source.

## Measure two things

1. **Agent response:** time from a declared visible screen change to the first relevant input. Keep a recording and the timing source. A model API round-trip is a different measurement and must have its own label.
2. **Scientific task:** original required checks passed, complete wall time, input counts and interventions. Instrument scanning, animations and robot motions remain in total wall time.

Use the same task version and initial condition when comparing operators. Record load/setup separately when claiming reaction speed. Keep failures and waits visible. The first release can focus on actual task demonstrations and add measured latency once a real operator is connected.

## Verified scientific trial

[Record](../evidence/skydive-labutopia-pick-seed17.json), [goal prompt](../dist/prompts/skydive-bottle-pick.txt), and [original-speed screen clip](../dist/media/skydive-labutopia-pick-seed17.mp4).

The client received screen video and clicked five visible controls: four robot skills and Submit. The task port reported a 168.61 mm bottle lift and success. No person intervened during the run, and the prompt did not give the skill sequence. The 16-second clip begins before the service connection and retains the full task interaction without cuts or speed changes. The client connection remained open until its 70-second cap; that cap is not the task duration.

The record wall time is **45.28 seconds from environment reset to submission**, including browser/client startup. Service command batches arrived about 3.44, 5.72, 7.83, 9.22 and 11.22 seconds after client launch. These are arrival timestamps, not inference latency or observation-to-action latency. No model ID or model-call telemetry was exposed.

This trial used high-level skills and proximity-gated grasp assistance. It establishes a working Skydive-service integration, not Cartesian spatial reasoning or a stable success rate. Direction controls are available for a separate test.

The launcher flags were `--mode linux --transport rust --no-mic --no-overlay --no-planner --timeout 70 --prompt "<goal>" --trace "<private file>"`. The model, capture and input implementation come from the upstream client; SkydivetoLab supplies the scientific interface and evaluator. Keep service traces and account information private. See the [compatibility result](../evidence/freefall-linux-compatibility.json).

`official_skydive: false` on these records denotes that the **official desktop client was not used**. The additional service field identifies the actual OpenAI Skydive service, and `official_client: false` explicitly identifies the unofficial Freefall client. Do not interpret client provenance as a model identity claim.

For shared reports keep `metadata.operator`, `trial_kind`, `assistance` and `official_skydive`; add `client`, `client_version` and the actual `model`/`service` when known. Robot command counts and browser clicks remain separate quantities. Action gaps are not model inference time.

## Direction-control trial

The separate [direction-control record](../evidence/skydive-direct-pick-seed17.json) passed at seed 17: **68 Cartesian / gripper commands, 139.26 mm lift, 121.97 seconds reset-to-submit and 116.262 seconds first-action-to-submit**. The service selected the directions and step sizes from main/top camera views, retried after empty grasps and submitted without human intervention. The fixed-wrist inverse-kinematics controller still executes each Cartesian command and uses proximity-gated grasp assistance.

The simulator advances during each command and pauses between commands. This is a screen-feedback direction-control test, not a continuous-world realtime-control benchmark. Service input requests are preserved separately from robot commands and model calls: the trace contains 77 click commands, including step selection and clicks that did not produce a robot action. Input-to-video NTP timestamps were zero in this client trace, so reaction latency cannot be recovered reliably.

Watch the [complete 1× recording](../dist/media/skydive-direct-pick-seed17-1x.mp4), [3× preview](../dist/media/skydive-direct-pick-seed17-3x.mp4) and [goal/interface prompt](../dist/prompts/skydive-direct-bottle-pick.txt). No movement sequence or target coordinates were supplied. One trial is not a success-rate estimate.

## Original AutoBio dual-arm pipetting

The [native pipette trial](../evidence/skydive-autobio-pipette-seed17.json) also passed via the same Skydive service and client: 8 original controller skills plus Submit, 14.23 simulated seconds, original stateful checker passed. The agent goal described the scientific task but did not provide a button sequence. No person intervened. The [1x screen recording](../dist/media/skydive-autobio-pipette-seed17-1x.mp4) preserves the complete interaction. The scene, liquid system, controllers and checker are original AutoBio components.

The evaluator logged client-session lifetime including shutdown, but did not independently freeze task wall time at submission. That session lifetime is not used as task wall time. The dashboard leaves the time cell blank, while reporting original success and robot commands. This is a high-level skill trial, not another Cartesian spatial-control trial.

## Original EDS point analysis

The [EDS point-analysis trial](../evidence/skydive-eds-point.json) passed all four selected upstream checks through the same Skydive service and client. It recorded six instrument clicks and 7.72 seconds from Start to Submit. The original visible tutorial hints were permitted. [Original-speed recording](../dist/media/skydive-eds-point-1x.mp4) and [goal prompt](../dist/prompts/skydive-eds-point.txt) are included. This is the declared point-analysis subset; the full elemental-mapping workflow was not completed or claimed.

## Original AutoBio thermal cycler

The [thermal-cycler trial](../evidence/skydive-autobio-thermal-seed17.json) passed via the same Skydive service and client: seven original controller skills plus Submit, 21.2 simulated seconds and the original lid-closure checker passed. [Original-speed recording](../dist/media/skydive-autobio-thermal-seed17-1x.mp4) and [goal prompt](../dist/prompts/skydive-autobio-thermal.txt) are included. It uses original controller skills, not direction control. The recorded client-session duration includes startup and teardown; task wall time stays blank.

A sixth actual trial completes the LabUtopia beaker-transport task port at seed 17: eight robot skills plus Submit; pickup, target position, height and release checks all pass. The exported wall time includes environment/browser/client startup. Motion previews are rendered separately from recorded commands and omit agent waiting; use original screen recordings for inspecting the actual interaction timeline.
