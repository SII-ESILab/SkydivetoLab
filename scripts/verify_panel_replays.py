"""Check GPT replay logs and count changes by the original control for nine systems."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from compare_systems import ROOT, read


def validate(reply_run, mode, replay):
    layout = reply_run["layout"]
    expected = []
    for step, reply in enumerate(reply_run["turns"], 1):
        x = round(1023 * reply["x"] / 1000)
        y = round(639 * reply["y"] / 1000)
        hits = [key for key, (_, (l, t, r, b)) in layout.items() if l <= x <= r and t <= y <= b]
        assert hits == ([reply["hit"]] if reply["hit"] else [])
        key = reply["label"] if mode == "label" else reply["hit"]
        if not key:
            continue
        action = layout[key][0]
        expected.append((step, action))
        if action == "submit":
            break
    events = replay["events"]
    assert expected == [(e["turn"], e["skill"]) for e in events]
    submitted = bool(events and events[-1]["skill"] == "submit" and not events[-1]["error"])
    assert replay["submitted"] == submitted
    assert replay["success"] == (submitted and events[-1]["passed"])
    if mode == reply_run["method"]:
        assert submitted and replay["success"] == reply_run["success"]
        assert [e["skill"] for e in events if not e["error"]] == reply_run["executed"]
        for e in events:
            message = reply_run["turns"][e["turn"] - 1]["feedback"]
            assert message == ("rejected " if e["error"] else "") + e["skill"]
    return tuple(expected)


def gather():
    for item in read("dispatch-20261220")["runs"]:
        assert item["match"]
        yield item["source"], item["origin"], item["task"], item["model"], item["seed"], item["results"]
    additions = read("gpt-replay-20261220") + read("astra-replay-20261221")
    remaining = {(r["source"], r["index"]): r for r in additions}
    assert len(remaining) == len(additions) == 36
    for source, tag in [("gpt-panel-20261220", "robots"), ("gpt-guided-20261220", "procedure"),
                        ("gpt-astra-20261220", "robots")]:
        content = (ROOT / (source + ".json")).read_bytes()
        for i, row in enumerate(json.loads(content)["attempts"]):
            item = remaining.pop((source, i))
            assert sha256(content).hexdigest() == item["sha256"]
            results = item["results"]
            assert set(results) == {"point", "label"}
            schedules = {validate(row, mode, result) for mode, result in results.items()}
            assert item["simulations"] == len(schedules)
            yield "procedure" if row.get("guided") else tag, row["method"], row["task"], row["model"], row["seed"], results
    assert not remaining


def main():
    groups = defaultdict(Counter)
    total = defaultdict(Counter)
    seen = set()
    for source, method, task, model, scene, results in gather():
        key = (source, method, task, model, scene)
        assert key not in seen
        seen.add(key)
        other = "label" if method == "point" else "point"
        pair = (results[method]["success"], results[other]["success"])
        groups[source, task, method][pair] += 1
        total[method][pair] += 1
    assert len(seen) == 108 and len(groups) == 6
    assert all(sum(counts.values()) == 18 for counts in groups.values())
    print("Source, task, original control / both passed, lost, recovered, both failed")
    for name, counts in [*sorted(groups.items()), *sorted(total.items())]:
        print(name, *(counts[k] for k in [(True, True), (True, False), (False, True), (False, False)]))
    for key, counts in total.items():
        assert counts[True, True] + counts[True, False] == {"point": 23, "label": 35}[key]


if __name__ == "__main__":
    main()
