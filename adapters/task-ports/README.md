# Scientific robot task ports

Three small tasks in a locally authored MuJoCo lab, with the articulated Franka Panda model from MuJoCo Menagerie. These are task ports, not the original LabUtopia or Labimus simulator. Records identify `implementation=mujoco-task-port`, `upstream_native=false`, the scene hash, MuJoCo version, seed and interface level.

| Task | Source | What is retained | Implementation differences |
| --- | --- | --- | --- |
| Reagent bottle pickup | LabUtopia `level1_pick` | Bottle pickup; lift more than 100 mm | MuJoCo, locally authored geometry and controller, our submission-time checker; original consecutive-step rule not reproduced |
| Beaker transport | LabUtopia `level2_TransportBeaker` | Pickup and placement; XY error <50 mm, height error <20 mm, gripper clearance >50 mm from inference criterion | MuJoCo, local scene/controller; records additionally require a recorded pickup and released grasp |
| Balance preparation | Labimus published weighing SOP, first four operations | Open door → place boat → close door → tare; boat center error ≤15 mm | Panda arm instead of humanoid dexterous hands; local balance model and checker; open-top windshield sized for Panda; no powder, scooping or 0.850 g weighing task |

The browser offers individual high-level skills and ±20 mm Cartesian jogs. Grasping uses a proximity-gated weld constraint, with finger/object collisions excluded for the assisted grasp. Door manipulation similarly uses an assisted weld. This interface measures skill selection and visual task progress; it does not measure low-level grasp synthesis or dexterous contact control. Each action can fail, and submission can fail. There is no solve-task button.

## Start

```bash
python3 scripts/setup_task_ports.py
uv venv --python 3.11
uv pip install --python .venv/bin/python -r adapters/task-ports/requirements.txt
.venv/bin/python scripts/task_ports.py
# http://127.0.0.1:8769/robots.html
```

The worker owns the simulation and renderer; HTTP requests receive cached frames while robot motions run. It renders at up to 10 frames/s and paces live simulation to approximately real time. `--fast` removes pacing. Reference recording runs as fast as the machine renders, with video encoded at 20 simulation frames/s; reference wall time is not agent latency.

```bash
.venv/bin/python scripts/task_ports.py --task labutopia-transport \
  --reference evidence/my-reference.json --video /tmp/my-reference.mp4
```

Operator, trial type and assistance are recorded by the browser. A run claimed as Skydive must be made by the actual service and identified separately. Supplied fixed-skill sequences are developer integration checks.

## Sources

- LabUtopia code/config revision: `8df72784265c375a327ffa3f0a0cf8c676f229a7`; [pick criterion](https://github.com/Rui-li023/LabUtopia/blob/8df72784265c375a327ffa3f0a0cf8c676f229a7/controllers/pick_controller.py), [transport criterion](https://github.com/Rui-li023/LabUtopia/blob/8df72784265c375a327ffa3f0a0cf8c676f229a7/controllers/pickplace_controller.py). MIT notice retained in `LABUTOPIA_LICENSE`. Original USD assets are not copied.
- [Labimus published operations and tolerances](https://labimus.github.io/), checked 2026-12-16. Public project repository at revision `caea61fd7336d79726d92340b6dc3b902051ae34` contains webpage/media, not simulation code. No Labimus code/assets are copied.
- [MuJoCo Menagerie Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/c78175e250ba36b0c131b8886bdce64eb77bb22a/franka_emika_panda), Apache-2.0. Downloads stay under ignored `.local/menagerie/`; installer uses `panda.lock.json` and retains the upstream license. Rendered videos depict this robot model.
