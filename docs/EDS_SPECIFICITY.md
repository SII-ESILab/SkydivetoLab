# A new EDS table can describe the wrong material

A table can be fresh and still fail to describe the intended spot. We tested the [two-reference rule](EDS_REFERENCE.md) on two previously selected [boundary examples](EDS_NEIGHBORS.md) at 1280 × 900. Each example has an intended point, its quantized point and the two adjacent horizontal codes. The first example was selected because both neighbors agree on the wrong phase. In the second, both agree on the intended phase. These cases illustrate a failure mechanism. They cannot estimate its prevalence.

## Two questions about the same output

1. Did this click generate a reading? We start separate sessions at reference tables 6 and 13. We restore the micrograph and click the test point in both. Exact agreement of the two final table crops means fresh. Distinct final crops retaining their respective prior readings mean stale. An isolated first click at the test point is the independent control.
2. Is that the intended table? We compare the isolated table with the one at the original unquantized coordinate. This second check needs an intended location.

We froze the crop and rule before collecting the new runs. Block two reverses the order of all 16 first-block runs. All 32 scored 4/4. Across the resulting 16 pairs, the detector flagged all four stale pairs. Of 12 fresh pairs, eight matched the intended table and four produced another table. Each spatial condition appears twice.

| First example at y = 471 | Intended x = 901 | Rounded x = 900 | Left x = 899 | Right x = 902 |
|---|---:|---:|---:|---:|
| Silicon wt% after reference A | 20.38 | 24.37 | 24.56 | 24.56 |
| Silicon wt% after reference B | 20.38 | 20.38 | 24.56 | 24.56 |
| Diagnosis | Intended | Stale | Other phase | Other phase |

The viewer uses only the changing table to identify a stale reading. The verifier additionally checks the two positions, browser events, control labels and curve identities against [isolated clicks](../dist/research/eds-neighbors-20261220.json). The original function calls the fresh class “valid”. Here “fresh” deliberately makes the scope explicit.

[Paired controls](../dist/research/eds-specificity-20261220.json) · [Interactive results](https://haochengwang23.github.io/SkydivetoLab/results.html#eds-reference)

    python3 scripts/verify_eds_specificity.py
