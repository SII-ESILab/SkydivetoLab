# Independent calibration exercise, v1

Status: development controls and browser verification; no agent result yet. This
is a local teaching/test simulation, not an upstream benchmark or physical assay.
The existing v1 quantification, endpoint dilution and v2 serial grades are unchanged.

## Scientific question and source

Can a screen agent collect reference measurements, invoke a fitted calibration,
prepare a diluted unknown and recover its original concentration? This removes
the old quantification task's supplied, constant `A = 0.020 C` relationship.

The statistical model and inverse relationship follow the NIST/SEMATECH
[models for instrument calibration](https://www.itl.nist.gov/div898/handbook/mpc/section3/mpc361.htm)
and [calibration of future measurements](https://www.itl.nist.gov/div898/handbook/mpc/section3/mpc366.htm):
`A = intercept + slope C + error` and `C_hat = (A - fitted_intercept) / fitted_slope`.
NIST's [data-collection guidance](https://www.itl.nist.gov/div898/handbook/mpc/section3/mpc362.htm)
motivates using five standards and repeated measurements. Our two immediate
readings per standard **do not** reproduce its temporal replication or demonstrate
instrument control, uncertainty coverage or metrological validity. We assume the
response family is linear; an agent does not discover or validate that assumption.

## Environment and assistance

- Entry point: `calibration.html`, engine `0.3.0-calibration.1`, record
  `skydive-lab/run-v3`, task revision `browser-calibration-v1`.
- Five protected standards B1–B5: 5, 10, 20, 30 and 40 µM, 200 µL each.
  S1 is an unknown 70–180 µM stock; B0 is buffer. A1–A6 are preparation wells.
- Seeds change unknown concentration, positive slope (0.012–0.020 AU/µM),
  nonzero intercept (0.025–0.075 AU), and deterministic bounded measurement noise.
  There is no response drift or nonlinear response. The declared valid optical
  interval is 0.05–0.95 AU, judged on ideal signal; valid readings receive uniform
  additive noise in [-0.0015, 0.0015) AU and round to four decimals.
- The ordinary browser `Fit reference curve` button requires two valid readings
  from **each** standard. It performs OLS with an intercept using all recorded
  standard readings, exposing fitted coefficients, residual standard deviation
  (`sqrt(SSE/(n-2))`), R², and inverse predictions.
  These computations are built-in assistance, not inferred agent mathematics.
  No exact confidence interval or dollar cost is claimed.
- The agent still selects standards, measurements, dilution volumes, mixing,
  fit invocation and original-concentration submission. The public observation
  does not reveal unknown mass, concentration or true response coefficients
  before submission. Source access is prohibited in a screenshot-only trial.
- Transfer bookkeeping uses the unchanged original liquid engine: no losses,
  exact mixing, perfect pipetting and one analyte. Standards are protected.
  Transfers into/out of a well and mixing invalidate its earlier readings.
  The reader does not consume liquid. The task has 30 lab actions, plus a final
  submission allowed when that limit has been reached. Lab actions are distinct
  from model policy requests and mouse/key events.

## Declared grading checks

All five checks must pass: a reference curve was fitted; a current valid reading
exists from a mixed A-row preparation containing sample analyte; such a reading
is from a preparation whose **true** concentration lies within 5–40 µM; original
concentration error is at most 3%; and the reader is ready. The interval check
explicitly prohibits extrapolation for this exercise. Displayed inverse predictions
use measured coefficients and can cross an interval boundary due to noise; grading
uses simulator truth rather than rounding a displayed estimate. This distinction
must remain explicit for any boundary-case interpretation.

No explicit procedural transfer route is required. Standards can be measured
before or after the unknown; the instrument response is stable during the run.
More standard readings can be added and the curve refitted. Old sample readings
may be analyzed under the new fit if their well state is still current. A fitted
curve or an oracle numeric guess alone cannot satisfy the evidence checks.

## Development/evaluation separation

The engine test sweeps development seeds 0–31 and checks atomic rejected actions,
missing calibration, current-state evidence, extrapolation, buffer substitution,
shared action budget and tampered replay. These direct engine calls make zero
model calls and zero agent trials. `validate_calibration_task.mjs` exports named
positive/negative controls separately from any agent-record index.

A future comparison needs a **new frozen plan** with exact page, engine, shared
driver, fit/UI, translation and evaluator hashes. Fresh seeds do not make the task
family unseen. Disclose built-in OLS assistance equally in every condition, retain
unsubmitted failures and unknown infrastructure outcomes, and review original
screen evidence plus replay before publication. Do not pool this task's results
with the old known-coefficient quantification or serial-procedure cohorts.
