# SkydivetoLab

**From Screen Actions to Robot Motion and Scientific Measurements**

[Paper · arXiv:2612.40507](https://arxiv.org/abs/2612.40507) · [Website](https://haochengwang23.github.io/SkydivetoLab/) · [Tasks](https://haochengwang23.github.io/SkydivetoLab/tasks.html) · [Demos](https://haochengwang23.github.io/SkydivetoLab/demos.html) · [Results](data/) · [简体中文](README.zh-CN.md)

SkydivetoLab lets a screen agent operate simulated laboratory robots and scientific software. Each trial connects the agent’s clicks to the operations they triggered and to the motion or measurement that followed.

[![Skydive operating a dual-arm robot in simulation](dist/media/dual-arm-pipetting-preview.jpg)](dist/media/dual-arm-pipetting-preview.mp4)

The platform includes 20 tasks across robot control, scientific instruments and browser experiments. This initial release includes examples of [tube transfer](dist/media/skydive-tube-transfer-seed101-1x.mp4), [dual-arm pipetting](dist/media/dual-arm-pipetting-preview.mp4) and [element mapping](dist/media/skydive-eds-area-maps-1x.mp4). We welcome [new tasks and reproducible trials](CONTRIBUTING.md).

## Reproduce the report

The main comparison covers ten agents and eight tasks. Each agent encounters two starting scenes per robot task and runs each scientific software task three times. The [data guide](data/) explains the 200 primary trials, paired tests and additional diffraction runs. Verify all four tables offline with Python 3.

```bash
python3 data/verify.py
```

## Start locally

The website requires **Node.js 20+** and has no npm dependencies.

```bash
git clone https://github.com/SII-ESILab/SkydivetoLab.git
cd SkydivetoLab
npm start
# http://127.0.0.1:8765
```

Recordings, task descriptions, results and browser experiments are available immediately. Live robot and instrument tasks require their local bridges.

For the direction-control robot workbench, use **Python 3.11**, a working EGL/OpenGL driver and `uv`:

```bash
uv venv --python 3.11
python3 scripts/setup_task_ports.py
uv pip install --python .venv/bin/python -r adapters/task-ports/requirements.txt
.venv/bin/python scripts/task_ports.py
# Keep npm start running in another terminal.
# http://127.0.0.1:8765/robots.html?task=labutopia-pick&control=direct&view=focus
```

Use the main and top cameras, choose 10/20/50 mm steps, operate the gripper, then submit and export. [Complete setup](docs/SETUP.md) covers original AutoBio tasks, scientific instruments and static hosting. [Agent quickstart](docs/AGENT_QUICKSTART.md) covers task URLs and prompts.

## Citation

Haocheng Wang, Sha Zhang, Youquan Liu, Ben Fei and Runnan Chen. [Download BibTeX](citation.bib) · [arXiv:2612.40507](https://arxiv.org/abs/2612.40507).

```bibtex
@misc{wang2026skydivetolab,
  title         = {{SkydivetoLab}: From Screen Actions to Robot Motion and Scientific Measurements},
  author        = {Wang, Haocheng and Zhang, Sha and Liu, Youquan and Fei, Ben and Chen, Runnan},
  year          = {2026},
  eprint        = {2612.40507},
  archivePrefix = {arXiv},
  primaryClass  = {cs.RO},
  url           = {https://arxiv.org/abs/2612.40507}
}
```

## Sources and license

The report uses [AutoBio](https://github.com/autobio-bench/AutoBio) and [LabOSBench](https://github.com/Su-ISE-2001/LABOSBENCH). The wider task library also draws on [LabUtopia](https://github.com/Rui-li023/LabUtopia) and [Labimus](https://labimus.github.io/). See the [MIT license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).
