# Does changing the score change the saved pattern?

The archive contains 20 XRD submissions with a save event. In 17, only the angle check (S4) failed. Scan and save settings agreed in each record. These records identify the settings to test. We compare files only from new scripted sessions.

| Start-angle actions | Start at scan | Passed | Same bytes as matched skip |
|---|---:|---:|---:|
| Skip | 5° | 0/14 | reference |
| Decrease at the minimum | 5° | 14/14 | 14/14 |
| Increase and reverse | 5° | 4/4 | 4/4 |
| Increase | 10° | 4/4 | 0/4 |

Each comparison holds specimen, step size, end angle (80°), rate setting (0.2) and repetition fixed. The first 16 runs crossed Aluminium and Salt NaCl at 0.01° with four actions in two blocks. We ran specimens in parallel and reversed the action order in block two. The next 20 runs extended the first two actions to five more settings across Aluminium, Salt NaCl and 316 Powder. Each pair ran concurrently with reversed launch order in block two. Together they cover all seven settings observed in the 17 submissions. The repeats check reproducibility within one simulator build. They do not add agent attempts.

The checker awards S4 for a click that leaves the angle at the minimum. We found five distinct files and the same five groups after decoding RGB. The simulator suggests a JPG name but delivers PNG bytes. In this build, step sizes within a specimen at 5° also gave identical files. A matching export establishes equality of the saved visualization. It says nothing about physical validity or historical file contents.

## Reproduce

Run `python3 scripts/verify_xrd_exports.py` at repository root to verify the [summary](../dist/research/xrd-exports-20261220.json) against released records and compare the stored digests. To collect fresh files, install the pinned LabOSBench simulator with `python3 scripts/setup_labosbench.py`. Start `python3 scripts/labosbench_bridge.py --port 8767` in a separate terminal. Use Playwright with Chromium or set CHROME_BIN to a Chrome executable. The summarizer requires NumPy and Pillow. Choose an empty output directory.

```sh
node scripts/xrd_artifacts.cjs /tmp/xrd-new/trials 8767
node scripts/xrd_artifacts.cjs /tmp/xrd-new/extension/trials 8767 '' coverage
python3 scripts/summarize_xrd_files.py /tmp/xrd-new > /tmp/xrd-new/summary.json
```

Compare files within the same run environment. Browser versions and fonts can affect rasterization. Session IDs and timestamps also change record hashes. The interactive plot shows the highest blue trace pixel per eight columns. The equality test uses the full downloaded files and all decoded RGB pixels.
