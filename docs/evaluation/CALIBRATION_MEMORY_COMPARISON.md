# Calibration: explicit operational-note comparison

This is an exploratory engineering baseline, not ScienceCUA, a new agent model,
resource-to-skill construction, skill evolution or an unseen-task evaluation.
The [calibration task](CALIBRATION_TASK.md) was developed and its grader audited
before these trials. Development seeds 0–31 and a human-driven browser smoke run
at seed 17 are excluded from agent comparisons.

## Conditions

Both conditions use the same official CLI persistent ephemeral conversation,
screenshot policy, low reasoning effort, interface, hidden task initialization,
coordinate-input driver, last 16 action/error entries, built-in OLS/inverse
prediction tools and 30 laboratory-action budget. Both retain their previous
conversation turns: the direct baseline is **not stateless**.

| Condition | Requested agent method | Difference |
| --- | --- | --- |
| Direct | `codex-session-screen-json-v2` | Existing action JSON, no explicit operational note |
| Explicit note | `codex-session-screen-memory-json-v1` | Same action JSON plus a model-authored `memory` string of at most 1,200 characters; the latest valid note is copied into the next request |

The note asks for concise observed task facts and remaining items, not hidden
reasoning. It does not expose evaluator data, documents or new tools. One policy
request returns one action and one note; there is no extra planning model call.
An invalid/oversized note rejects that response's action and consumes its request
and wall time. The prior valid note remains. A valid note is adopted after the
input driver accepts the action, which does not guarantee its UI effect.

This treatment changes output schema and prompting as well as explicit memory.
Any difference is therefore an effect of the complete specified method condition,
not proof that persistent conversations lack memory. It can add input/output
tokens and latency. CLI output-token caps are unavailable; 1,200 characters is not
a token or cost cap. All raw notes stay private. Public summaries may report note
length/update counts, but do not publish the policy's note contents.

## Prespecified comparison

- Requested CLI identifiers: `gpt-5.6-sol` and `gpt-5.6-terra`; underlying identities
  remain independently unverified.
- Seeds 501, 502, 503, one fresh attempt per requested model/condition/seed:
  12 planned cells, six in each separately exported cohort. Seeds change response
  slope, intercept, unknown concentration and noise; task family and standards
  stay fixed. No task-generalization or randomized causal claim.
- Per attempt: 480 s agent wall budget, 100 policy requests, 40 s per-request
  timeout, 1280×900 pixels, low reasoning effort, no static notes or documents.
  These are a new budget/cohort; do not pool older 180/360-s studies.
- Seed order ascending; model order Sol/Terra for 501/503 and Terra/Sol for 502.
  Within a model/seed pair, condition order alternates by seed-index plus fixed
  model identity index (Sol=0, Terra=1), independently of execution order.
  The frozen v2 master plan lists the exact 12-cell order.
  Order is balanced and deterministic, not randomized.
- No whole-trial retries. Stop the queue on any infrastructure error, retain
  the unknown result, diagnose and explicitly audit any continuation of other
  unattempted cells. Never change frozen task/driver/settings mid-cohort.

Before the first policy request, freeze both cohort plans and the master order
with their exact shared implementation hashes and publish source. A source
release is not required before testing; prior ZIPs remain immutable. A collector
requires the correct method, note limit, budget and driver hash for each cohort.

An initial v1 master plan accidentally coupled condition order to within-seed
execution position, leaving each requested model with a constant first condition.
It was superseded **before any model call**; its three JSON plans remain as unused
planning artifacts, with a separate supersession audit. Only the v2 plans are to
be executed. The three-seed design still has unequal 2:1 order counts within a
model, so balancing does not remove all possible order effects.

## Outcomes and review

Report completion `k/scored`, infrastructure availability, 95% Wilson intervals,
per-seed paired outcomes and submitted wall time (with observed counts), policy
requests, returned token coverage, note update/length counts and laboratory
actions. Numerical estimates are compared to simulator truth only. Calibration
coefficients, coverage and current/bracketed sample-evidence checks are separately
auditable; standards are not independent agent trials. Failed/unsubmitted trials
remain failures with missing unobserved check fraction, rather than invented zeros.
Infrastructure errors remain unknown and outside the scored denominator. At most
three pairs per requested model cannot support a robust method/model ranking.

Inspect every original last screen and independent replay before public export.
Raw recordings need a separate whole-video privacy review before publication;
reviewing their scientific ending alone does not authorize publishing every frame.
