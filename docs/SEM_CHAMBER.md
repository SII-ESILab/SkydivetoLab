# Can a scan pass with the SEM chamber flagged open?

Yes. The simulator awards the closing check S3 on a click labeled CLOSE. It flips the open flag on each click, even while the label still shows OPEN. Two rapid OPEN clicks therefore leave it closed without S3. A later CLOSE click reverses the flag again.

## Eight full scans

The rows give the labels observed at each click. Each block ran all four scripts once. Block two reversed the order. Each row reproduced in both blocks.

| Chamber clicks | Voltage tick | S3 | Flag at Save | Checks at submission |
| --- | --- | --- | --- | --- |
| OPEN → CLOSE | 10 kV | yes | closed | 11/11 |
| OPEN → OPEN | 10 kV | no | closed | 10/11 |
| OPEN → OPEN → CLOSE | 10 kV | yes | open | 11/11 |
| OPEN → CLOSE | 15 kV | yes | closed | 11/11 |

We clicked 1.9 s after Vent. The second click followed either the first click or the appearance of CLOSE by 350 ms. Only the retry script clicked again at 8 s if CLOSE was enabled. After 14 s all four scripts evacuated, picked WOOD, switched on HT, set voltage, set contrast and coarse focus at 65%, ran Slow Scan 1, saved the image and submitted. Every run downloaded a PNG. S7 accepted the change to index 2 (15 kV) as well as index 1 (the requested 10 kV). We read the labeled detents. The internal brightness scale cannot establish a physical voltage.

## Where the discrepancy arises

In LabOSBench revision 1ce7e1bf49f8947d2b91142e573ce6ca653aea63, static/benchmark_sem.js handles the chamber click by button text and the voltage slider by interaction. SEM_simulator.js toggles chamberOpen immediately and updates the button after animation. Free mode can re-enable controls five seconds after loading.

* Six initial probes sampled state at 12 s. One OPEN left the flag open. A second rapid click closed it before loading ended. Neither earned S3. Waiting for CLOSE earned S3 with the flag closed.
* Six further probes compared opening 1.9 or 6.4 s after Vent, with the same rapid second click. At 8 s after the first OPEN the early group could retry in 3/3 cases. At 14 s it had S3 and an open flag in all three. In the later group CLOSE was disabled in 3/3 cases at retry time. All three remained closed without S3.
* Of twelve archived submissions eight have S3 and a closed flag at the last logged save. Of the other four, three are open and one is closed. None shows the new full-credit discrepancy. This controlled example establishes that the states can disagree. It does not estimate how often a model encounters it.

One interrupted timing probe was resumed from a fresh page. An initial setup attempt selected WOOD during evacuation and a menu blocked Slow Scan. It never submitted. All eight measured scans used the visible menu 2.4 s after Evacuate. The records describe a simulator only. No grade was changed and these runs add no agent successes.

## Reproduction

Run `python3 scripts/verify_sem_chamber.py` to check the released event extracts, plan digests and archive. For new captures use the local bridge and Playwright with Chromium. Keep the bridge in a separate terminal.

```sh
python3 scripts/setup_labosbench.py
python3 scripts/labosbench_bridge.py --port 8767
```

```sh
out=$(mktemp -d)
for study in trials repeat full
do
  node scripts/sem_chamber.cjs "$out/$study" 8767 "$study"
done
python3 scripts/export_sem_chamber.py "$out" > "$out/runs.json"
```

Set CHROME_BIN for a system Chrome. The bridge also writes local submission records. Each block uses fresh pages. The event times and PNG hashes identify a capture and can vary across machines. Compare click labels, state flags and scored checks.
