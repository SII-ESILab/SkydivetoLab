"""Check matched placements and test three frozen recovery predictions."""
import json
import sys
from collections import Counter
from itertools import combinations
from math import dist
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "dist/research"
file = root / "interior-20261220.json"
cuts = dict(gap=6.7604365, source=218.0, distance=364.8879438344693)
seeds = range(1801, 1809)
levels = [164, 200, 236]
x_pairs = [(282, 282), (318, 318), (282, 318), (318, 282)]

def passed(row):
    return row["events"][-2]["predicate"]

def features(row):
    return dict(gap=row["events"][3]["separation"],
                source=abs(row["source"][1]),
                distance=dist(row["source"], row["target"]))

def check_fit():
    original = json.loads((root / "transfer-scenes-20261220.json").read_text())["records"]
    scenes = {r["seed"]: r for r in original}
    earlier = json.loads((root / "late-lift-20261220.json").read_text())["recovery"]
    fit = [r for r in earlier if r["kind"] == "move" and r["delay"] == 150]
    assert sorted(r["seed"] for r in fit) == list(range(1601, 1609))
    x = [features({**scenes[r["seed"]], **r}) for r in fit]
    for name, cut in cuts.items():
        vals = sorted(set(q[name] for q in x))
        options = [(a + b) / 2 for a, b in zip(vals, vals[1:])]
        def correct(t):
            return sum((q[name] < t) == passed(r) for q, r in zip(x, fit))
        assert max(options, key=correct) == cut
        print("fit", name, cut, correct(cut), "/ 8")
    return fit[0]

def score(rows):
    n = len(rows)
    pos = sum(map(passed, rows))
    print("passes", pos, "of", n, "majority", max(pos, n-pos))
    predictions = {}
    for name, cut in cuts.items():
        pred = [features(r)[name] < cut for r in rows]
        matrix = Counter((passed(r), p) for r, p in zip(rows, pred))
        tp, fn, fp, tn = [matrix[t] for t in [(1,1), (1,0), (0,1), (0,0)]]
        bal = round(0.5 * (tp/pos + tn/(n-pos)), 5) if 0 < pos < n else None
        print(name, "TP FN FP TN", tp, fn, fp, tn, "correct", tp+tn, "balanced", bal)
        predictions[name] = [p == passed(r) for p, r in zip(pred, rows)]
    for a, b in combinations(cuts, 2):
        counts = Counter(zip(predictions[a], predictions[b]))
        print(a, "only", counts[True,False], b, "only", counts[False,True])

def audit(rows):
    ref = check_fit()
    grid, arms, states = {}, {}, {}
    for r in rows:
        s, c, d = r["seed"], r["cell"], r["delay"]
        assert s in seeds and c in range(9) and d in (0, 150)
        sx, tx = x_pairs[(s-1801) % 4]
        assert r["source"] == [sx, -levels[c//3]] and r["target"] == [tx, levels[c%3]]
        assert r["source_sha256"] == ref["source_sha256"]
        assert r["arm_sha256"] == arms.setdefault(s, r["arm_sha256"])
        e = r["events"]
        assert "abort" not in r and not any(r["warnings"]), (s, c, d)
        assert all(a["error"] is None and not a["resets"] for a in e)
        assert [a["skill"] for a in e] == [a["skill"] for a in ref["events"]]
        assert e[3]["steps"] - e[2]["steps"] == d and 0 <= r["contact"] <= d
        assert e[3]["sim_s"] == round(e[2]["sim_s"] + d * .002, 3)
        grip = e[2]["qpos_sha256"]
        assert states.setdefault((s,c//3),grip) == grip
        if not d:
            assert e[3]["qpos_sha256"] == grip
        assert e[-2]["submitted"] and e[-1]["steps"] - e[-2]["steps"] == 500
        for a in e[-2:]:
            assert a["predicate"] == (a["body_xy"] < 15 and 829 < a["height"] < 831)
        grid[s,c,d] = r
    assert len(grid) == len(rows)
    print(len(grid), "runs", len(set(arms.values())), "initializations", len(set(states.values())), "grips")
    for c in range(9):
        pairs = [(grid[s,c,0], grid[s,c,150]) for s in seeds if (s,c,0) in grid and (s,c,150) in grid]
        assert all(a["events"][:3] == b["events"][:3] for a,b in pairs)
        print(c, len(pairs), "pairs, passes", sum(passed(a) for a,b in pairs), sum(passed(b) for a,b in pairs))
    assert len(grid) == 144 and len(set(arms.values())) == 8 and len(set(states.values())) == 24
    print("changed after hold", sum(passed(r) != r["events"][-1]["predicate"] for r in rows))
    for s in seeds:
        triplet = [grid[s,c,150] for c in (2,4,6)]
        delta = {tuple(b-a for a,b in zip(r["source"],r["target"])) for r in triplet}
        assert len(delta) == 1 and next(iter(delta))[1] == 400
        print(s, "equal displacement", [int(passed(r)) for r in triplet])
        score([grid[s,c,150] for c in range(9)])
    print("pooled")
    score([r for r in rows if r["delay"] == 150])

    print("direct, delayed", Counter((passed(grid[s,c,0]),passed(grid[s,c,150])) for c in range(9) for s in seeds))
    for r in rows:
        if not r["delay"] and not passed(r):
            print(r["seed"],r["cell"],"direct failure in mm",[(e["skill"],e["height"]) for e in r["events"][-4:]])
    for c in range(9):
        print("cell",c,"gap range",min(grid[s,c,150]["events"][3]["separation"] for s in seeds),max(grid[s,c,150]["events"][3]["separation"] for s in seeds))

if __name__ == "__main__":
    if len(sys.argv)>1:
        source = Path(sys.argv[1]) / "runs"
        records = [json.loads(f.read_text()) for f in sorted(source.glob("*.json"))]
        audit(records)
        if "--export" in sys.argv:
            file.write_text(json.dumps(dict(cuts=cuts, runs=records),separators=(",",":"))+chr(10))
    else:
        data = json.loads(file.read_text())
        assert cuts == data["cuts"]
        audit(data["runs"])
