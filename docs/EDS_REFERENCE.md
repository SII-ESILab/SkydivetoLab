# Can two reference readings expose a stale result?

A valid second point can give exactly the same spectrum as the first. An unmapped point can also leave the previous spectrum on screen. Rejecting every unchanged reading discards valid measurements.

## Paired check

Use separate sessions. First obtain table 6 in session A and a different reference table in B. In each session close the dialog, restore the micrograph and click the same target. Compare the element and weight percentage columns using exact RGB equality. At widths 1280, 1024 and 1440 the crop bounds in left, top, right, bottom order are (118,502,410,746), (40,482,310,706) and (130,546,454,821).

* If the two final crops agree, classify the reading as valid.
* If each final crop preserves its own distinct reference, classify it as stale.
* Count any other pattern as unresolved and incorrect.

The decision uses only table pixels. A separate isolated click supplies the label. The earlier A runs were known when the B check was designed. We added 24 B submissions. All 48 submissions scored 4/4.

|Test|Stale readings detected / 6|Valid readings rejected / 18|
|---|---:|---:|
|Trust workflow score|0|0|
|Reject unchanged A|6|12|
|Reject unchanged B|6|6|
|Compare both references|6|0|

The 24 comparisons cover four target choices at three widths in two orders. These repeat 12 target and width combinations. All comparisons resolved. This is a controlled diagnostic for a repeatable simulated display. Other points, noisy measurements and autonomous use remain untested.

Run `python3 scripts/verify_eds_reference.py` from the repository root. The check joins the [new runs](../dist/research/eds-reference-20261220.json) to the [first sessions](../dist/research/eds-identity-20261220.json) and isolated controls. It verifies click locations, table identities, crop equality and the confusion counts. Each row stores four pixel difference counts in order A versus final A, B versus final B, A versus B, final A versus final B.
