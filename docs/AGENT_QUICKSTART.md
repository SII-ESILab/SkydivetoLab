# Screen-agent quickstart

Use the same visible task interface for humans and agents. The environment does not require a proprietary agent SDK.

## Browser sandbox

Start `npm start`, then open one of these URLs:

- Unknown sample: `http://127.0.0.1:8765/sandbox.html?task=quantify&seed=17&view=lab#lab`
- Serial dilution: `http://127.0.0.1:8765/sandbox.html?task=dilution&seed=17&view=lab#lab`
- Instrument recovery: `http://127.0.0.1:8765/sandbox.html?task=recovery&seed=17&view=lab#lab`

Use a clean browser profile or start a new run. If an old session was restored, confirm the intended task and seed before starting the timed attempt. Record any reset. Give the operator the matching plain-text prompt in `dist/prompts/`, record the screen, then export the result. For a screen-only trial, the operator sees the rendered task interface; direct state/API/console access would change the interface level and must be reported.

The published static site supports the same relative URLs. Replace the localhost origin with the deployed site origin.

## Native AutoBio

Follow README setup, start `.venv/bin/python scripts/autobio_bridge.py`, then open `http://127.0.0.1:8766/native.html`. The mode banner must say **Live native environment**. The reference replay on a static host does not accept new simulator actions.

Give the operator `dist/prompts/autobio-thermal-cycler.txt`. Each button invokes an upstream controller skill. Declare this high-level interface in the trial report. The original task checker runs on submission; export the JSON afterward and replay it with `--verify`.

For an operator on another computer, an SSH tunnel can forward the local service without exposing the simulator publicly:

```bash
# Run on the operator's computer; replace the SSH destination.
ssh -N -L 8766:127.0.0.1:8766 ubuntu@YOUR_LINUX_HOST
# Then open http://127.0.0.1:8766/native.html on that computer.
```

## Scientific instruments

```bash
python3 scripts/setup_labosbench.py --instruments xrd eds sem spm
python3 scripts/labosbench_bridge.py
# http://127.0.0.1:8767/instruments.html?task=eds-point
```

The selector lists seven task variants. Download the matching prompt from the page. Set operator, run type and assistance before pressing Start. Then operate the original instrument controls and click Submit and check. Export the run JSON; local server records are also saved under `evidence/private/instruments/`.

Use `benchmark.html` to import and inspect task results, or `npm run report -- your-run.json` for a JSON summary. The prompt explicitly permits the upstream on-screen tutorial hints. This is a tutorial-assisted interface. Frontend checker output is recorded without claiming independent replay verification.

A static build can serve all four instrument families. After setup, run `python3 scripts/build_instruments.py --instruments xrd eds spm sem`. For a project GitHub Pages site, add `--base-path /SkydivetoLab`. Static exports are saved in the browser until downloaded.

## Report what actually ran

Use `docs/TRIAL_PROTOCOL.md`. Record actual agent, model/application version when available, task, seed, wall time, simulated time, interface level, assistance and attempts. A developer-guided reference sequence is a development check. Use `service: OpenAI Skydive` for a verified actual service trial and record the client separately. The legacy `official_skydive` flag is true only for the official desktop client, not Freefall.

## Direction-controlled scientific robot

Start the task-port server and `npm start` as in README. Open `http://127.0.0.1:8765/robots.html?task=labutopia-pick&control=direct&view=focus`. Select Direction control if an earlier run is restored. Use 10/20/50 mm XYZ moves and gripper controls. The backend rejects high-level robot skills in direction mode. The main view, top view and gripper trail are visible to the operator. Proximity-gated grasp assistance is still used; report it.

For an evaluator-prepared run, append `trial=1&operator=YOUR_AGENT&kind=agent_trial` after selecting the intended mode and seed. This hides reset, task selection and mode switching during the attempt. Start the actual screen agent separately and provide only the goal. A Linux Freefall example is documented in [Agent options](AGENT_OPTIONS.md).

Dual-arm pipetting runs at `http://127.0.0.1:8770/pipette.html` after `.venv/bin/python scripts/autobio_pipette.py`. When using `npm start`, the shared navigation and proxy keep the page at `http://127.0.0.1:8765/pipette.html`.
