# Browser-task scope audit

The browser engine and the frozen 18-cell protocol are unchanged. These locally
authored simulations do not model a physical liquid handler, measurement
uncertainty calibration, contamination or scientific assay validity.

## Dilution endpoints versus a serial procedure

The interface title is **Serial dilution**, but the visible objective asks for
A1/A2/A3 at 40/20/10 µM, at least 100 µL each, mixed, with valid readings. The
original grade checks those endpoints. It does not require transfers from A1
to A2 to A3; preparing each target directly from the 80 µM stock is allowed.
Reports therefore describe this as a dilution-target task. A success alone is
not evidence that an agent executed a serial dilution procedure.

The grade also accepts any historical valid reading for each target well. It
does not require remeasurement after a change in concentration. A separate
post-hoc audit reconstructs concentration at each well's last valid reading
and compares it with the final concentration. Removing liquid from a mixed
well without changing its concentration does not count as a mismatch.
These diagnostics do not replace or repair the original score.

`scripts/audit_browser_tasks.mjs` retains three deterministic development
controls: direct stock preparation, omission of one required measurement, and
a valid reading followed by a concentration change without remeasurement.
They call the engine API directly, use no model, and are not browser-policy
trials. All control actions and original results are included in the audit.

The same script reports actual preparation routes and measurement-state
consistency for every submitted dilution attempt. It uses only evaluator
records, never exposes hidden state to a tested policy, and requires complete,
reviewed public results for final output. `--preview` writes only under
`.local/evaluation`. This audit was introduced after observing some outcomes;
it is not a preregistered secondary endpoint.

## Quantification and recovery

The original outcome requires a numerical estimate within 3%, at least one
valid measurement and no remaining reader fault. Numerical agreement is with
the simulator's own hidden concentration, not an independent laboratory
measurement. Recovery uses a lid interlock for odd seeds and an expired
calibration for even seeds. In the frozen 301–303 cohort this gives two lid
instances and one calibration instance per model; it does not establish
coverage of general instrument failures.

Future stronger procedural or measurement-freshness requirements need a new
task/engine revision, fresh development controls and a separate frozen
evaluation. Existing attempts retain their original task version and scores.
