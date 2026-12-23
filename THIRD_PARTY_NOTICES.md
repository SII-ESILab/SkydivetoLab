# Third-party notices

The MIT license in this repository applies to original SkydivetoLab code and documentation. It does not relicense third-party software, instrument/robot assets, rendered depictions or linked research projects.

## AutoBio

The native adapter uses [autobio-bench/AutoBio](https://github.com/autobio-bench/AutoBio), pinned to `08504213356cbfe9a82bcd33a43cd282945a45df`. The original scene, robot/instrument assets, controllers and task checker belong to their respective upstream authors. Source downloads are kept outside version control in `.local/autobio/`; this repository does not vendor them. The demonstration video is rendered from that upstream scene and is distributed as attributed demonstration material, not as a newly MIT-licensed asset. Check upstream asset terms before any further redistribution.

Reference: [AutoBio paper](https://arxiv.org/abs/2505.14030). Dependencies (including MuJoCo, JAX, toppra, NumPy and imageio-ffmpeg) retain their respective licenses.

## LabOSBench and MyScope

The instrument adapter uses [LabOSBench](https://github.com/Su-ISE-2001/LABOSBENCH), pinned to `1ce7e1bf49f8947d2b91142e573ce6ca653aea63`. Downloaded source is kept under ignored `.local/labosbench/`. Optional static builds copy the selected instrument pages into ignored `dist/static/` with their original notices. These assets are excluded from the portable source ZIP.

Instrument simulations include MyScope material by Andres Vasquez / Microscopy Australia, with CC BY 4.0 notices in the source files. Original notices and attribution are preserved. LabOSBench checker and other upstream code remain subject to their own upstream terms. SkydivetoLab adds a workbench and record export; it does not claim authorship of these simulations.

## LabUtopia and Labimus task ports

[LabUtopia](https://github.com/Rui-li023/LabUtopia), pinned to `8df72784265c375a327ffa3f0a0cf8c676f229a7`, supplies bottle pickup and beaker transport definitions and positional criteria. Its MIT code notice is retained under `adapters/task-ports/LABUTOPIA_LICENSE` and `adapters/labutopia/LICENSE`. The portable task scenes do not copy its USD assets. Native installation downloads keep assets in an ignored directory; upstream asset terms remain applicable and are not replaced by our MIT license.

[Labimus](https://labimus.github.io/) supplies published balance preparation steps and the 15 mm placement tolerance. We independently implement a preparation subset. No Labimus source, media or assets are included. The task port does not reproduce its humanoid, powder physics or precision weighing benchmark.

The portable tasks depict the Apache-2.0 [MuJoCo Menagerie Franka Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/c78175e250ba36b0c131b8886bdce64eb77bb22a/franka_emika_panda). The installer retains the upstream license under the ignored asset directory. Rendered demonstration videos depict that model. Our lab props are authored locally.

## Other task sources

[LabDojo](https://github.com/LabDojo/LabDojo) supplies public workflow themes for the independent optical sandbox; no private simulator or official LabDojo grading code is included. EmbodiedLab and SafeLab are catalog entries with their published integration status. This project is not affiliated with OpenAI or the linked research projects.

## Website fonts

The website requests DM Sans and Space Grotesk through Google Fonts; system fonts are used if the request fails. The fonts retain their upstream open font licenses. No font files are copied into this repository.

## Skydive client used in recorded trials

Actual service trials used [colonelpanic8/freefall](https://github.com/colonelpanic8/freefall), version v0.4.2, an unofficial client for the OpenAI Skydive service. The client binaries, account credentials and raw service traces are not distributed in this repository. Client provenance and task assistance are recorded with each trial. OpenAI Skydive is not a model released by this project.

## Navigation icon

The GitHub mark is from [GitHub Octicons](https://github.com/primer/octicons), under the MIT license. Its notice is included in `dist/licenses/github-octicons-MIT.txt`.
