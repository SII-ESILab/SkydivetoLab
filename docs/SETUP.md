# Local setup and reproduction

## Try the website

Requires Node.js 20 or newer; the static website has no npm dependencies.

```bash
npm start
# http://127.0.0.1:8765
```

Open the AutoBio workbench to watch the real simulation recording and download its reference record. Use the directory filters to inspect connected, planned and watched projects. The optical sandbox runs entirely in the browser.

For GitHub Pages or another static host, publish the contents of `dist/`. The main application uses relative links. Build original instrument pages for the target path with `python3 scripts/build_instruments.py --base-path /SkydivetoLab`. Use no base-path argument for a domain-root site or localhost.

Download the [source archive](https://github.com/SII-ESILab/SkydivetoLab/archive/refs/heads/main.zip) or clone the repository to obtain the task code, records and verification scripts.

## Run LabUtopia and Labimus task ports

```bash
python3 scripts/setup_task_ports.py
uv pip install --python .venv/bin/python -r adapters/task-ports/requirements.txt
.venv/bin/python scripts/task_ports.py
# http://127.0.0.1:8769/robots.html
```

Bottle pickup and beaker transport use positional criteria from LabUtopia. Balance preparation implements the first four operations of Labimus's published weighing workflow. All three use a locally authored MuJoCo lab, the Menagerie Panda arm and proximity-gated assisted grasps. They are task ports, not original upstream simulators or official benchmark scores. The balance reference currently fails during tare; the failed checks and collision error remain in its record. No powder or precise-mass weighing is implemented.

The live interface offers a main camera, top view, gripper trail, direction buttons with 10/20/50 mm steps and a separate skill mode. Direction mode accepts only Cartesian moves, gripper open/close and Submit. It streams camera updates during each command and exports progress, simulation time, robot command count and operator metadata. `npm start` forwards robot and instrument requests to their running local bridges, keeping navigation on one origin. See [task port details](../adapters/task-ports/README.md).

## Run scientific instrument tasks

```bash
python3 scripts/setup_labosbench.py --instruments xrd eds sem spm
python3 scripts/labosbench_bridge.py
# http://127.0.0.1:8767/instruments.html
```

Choose a task, name the operator and assistance, then start. Submit through the workbench and export JSON. Seven workflows cover XRD, EDS, SEM and SPM. Original LabOSBench instrument controls and subtask checkers are preserved. Source is pinned and every downloaded asset is checked against its Git blob hash.

For a static site with playable XRD and EDS pages, run `python3 scripts/build_instruments.py` after downloading those instruments, then publish `dist/` at the domain root. Browser-only runs can be exported; local adapter runs also save to `evidence/private/instruments/`. Generated third-party assets are excluded from Git and the source ZIP.

## Task results

Open `benchmark.html` to view agent trials and development records, import exported JSON and compare tasks. Imports stay in the browser. To summarize records offline:

```bash
npm run report -- evidence/labosbench-eds-development.json evidence/labosbench-xrd-development.json
```

The summary groups by task version, operator, run type and assistance. Missing model telemetry stays missing. See [metric definitions](METRICS.md) for optional call logs and reporting details.

## Run the live AutoBio tasks

Tested on Ubuntu 20.04, Python 3.11 and MuJoCo 3.3.0 with EGL rendering. Requires a working OpenGL/EGL driver. This component runs locally; static hosting serves its reference video, not a remote MuJoCo session.

```bash
python3 scripts/setup_autobio.py
uv venv --python 3.11
uv pip install --python .venv/bin/python -r adapters/autobio/requirements.txt
.venv/bin/python scripts/autobio_bridge.py
# http://127.0.0.1:8766/native.html
# Dual-arm pipetting (separate terminal):
.venv/bin/python scripts/autobio_pipette.py
# http://127.0.0.1:8770/pipette.html
```

The setup script downloads a SHA-256-checked source archive pinned to commit `08504213356cbfe9a82bcd33a43cd282945a45df`. It stores upstream files in ignored `.local/autobio/`. To use an existing download, pass `--archive /absolute/path/to/source.tar.gz`. Read the upstream terms before reusing third-party assets.

On the live page, select robot skills, inspect the updated camera, submit, then export the run. The interface exposes high-level controller skills; it does not require an agent to generate joint trajectories. The server binds only to localhost and accepts same-origin JSON mutations.

## Reproduce the evidence

```bash
npm test
npm run verify -- evidence/development-quantify-seed17.json
.venv/bin/python scripts/autobio_bridge.py --verify evidence/autobio-reference-seed17.json
# replay_match: true, native_success: true
```

Generate a fresh native reference record and video:

```bash
.venv/bin/python scripts/autobio_bridge.py \
  --reference evidence/autobio-reference-seed17.json \
  --video dist/media/autobio-reference-seed17.mp4
```

| Record | What it establishes |
| --- | --- |
| `evidence/autobio-reference-seed17.json` | Eight fixed controller actions, 21.2 simulated seconds, original checker passes at seed 17 |
| `dist/media/autobio-reference-seed17.mp4` | Frames rendered from that native controller run |
| `evidence/development-quantify-seed17.json` | Developer browser operation of the independent optical task; replayable |

**Skydive service is connected through the unofficial Freefall v0.4.2 client.** The direction-control trial passed bottle pickup at seed 17 using 68 Cartesian/gripper commands in 121.97 seconds reset-to-submit. A separate skill-button trial passed with four robot skills and Submit. Both use proximity-gated grasp assistance, and the simulator pauses between commands. Each interface has one trial; no stable success rate or continuous-world real-time claim is made. See [the direction-control record](../evidence/skydive-direct-pick-seed17.json) and [client details](AGENT_OPTIONS.md). Fixed controller demonstrations and developer browser checks remain separate. See [the trial protocol](TRIAL_PROTOCOL.md) for reporting requirements and [agent quickstart](AGENT_QUICKSTART.md) for task URLs and prompts.

## Rebuild the short motion previews

After installing the original AutoBio and task-port environments, run:

```bash
.venv/bin/python scripts/render_previews.py transport pipette thermal pickup
```

The renderer replays recorded agent commands, checks that submitted outcomes and simulation timestamps match, then renders 60 fps motion clips. Agent waiting is omitted and playback speeds are documented in `dist/media/previews.json`. Original screen recordings and benchmark records are unchanged. This is a visualization replay, not another agent trial.

## Original tube rack transfer

After the AutoBio setup above, run `.venv/bin/python scripts/autobio_transfer.py` and open `http://127.0.0.1:8792/transfer.html`. The seed selects the source tube and destination rack slot. This uses original AutoBio physics, expert-derived stepwise skills and the unchanged positional checker. The hosted workbench provides a verified Skydive command replay and original recording; new robot actions require this local bridge. See [prospective evaluation conditions](EVALUATION_20261218.md) for bounded repeated trials.

### Original AutoBio dual-arm cap removal

```bash
.venv/bin/python scripts/autobio_unscrew.py --port 8793
# http://127.0.0.1:8793/unscrew.html
```

The eight controls select expert-derived, object-aware skills; the unscrew control invokes the original four-cycle rotation/regrasp macro. The original `screw_loosen.py` predicate checks cap/body separation above 0.15 m, cap-finger contact and absence of nut-bolt contact. It does not certify torque, sterility or independent tube stability. Development seeds 0–4 pass from initially false states; omitting the unscrew step fails. Five prespecified Skydive evaluation seeds 101–105 are retained, all submitted successfully. The hosted preview replays seed-101 commands at 2× simulation speed, omitting agent waiting; the complete original screen recording is linked separately.
