# SkydivetoLab

[论文 · arXiv:2612.40507](https://arxiv.org/abs/2612.40507) · [项目网站](https://haochengwang23.github.io/SkydivetoLab/) · [任务库](https://haochengwang23.github.io/SkydivetoLab/tasks.html) · [演示](https://haochengwang23.github.io/SkydivetoLab/demos.html) · [实验数据](data/) · [English](README.md)

SkydivetoLab 是面向科学场景的开放任务与评测平台。智能体通过屏幕操作模拟机械臂和科学仪器，平台记录每次点击触发的操作、机械臂的动作和仪器给出的测量结果。

[![Skydive operating a dual-arm robot in simulation](dist/media/dual-arm-pipetting-preview.jpg)](dist/media/dual-arm-pipetting-preview.mp4)

首批开放 20 项任务，覆盖机器人操作、科学仪器和浏览器实验。技术报告选择其中 8 项进行比较，10 个智能体共参与 200 次主实验。[实验说明](data/) 列出了主表、配对实验和额外衍射测试各自的数据来源。欢迎[贡献任务与实测记录](CONTRIBUTING.md)。

## 本地使用

安装 Node.js 20 或更高版本，进入仓库目录运行 `npm start`，访问 http://127.0.0.1:8765 。实时机器人与仪器操作还需要[启动本地模拟服务](docs/SETUP.md)。使用 `python3 data/verify.py` 可离线核对论文的四张表。

## 引用

[下载 BibTeX](citation.bib) · [arXiv:2612.40507](https://arxiv.org/abs/2612.40507) · [第三方项目与许可](THIRD_PARTY_NOTICES.md)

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
