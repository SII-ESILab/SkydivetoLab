"""Print goal-only outcomes and paired follow-ups from the released records."""
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "dist" / "research"


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text())


def select(rows, **fields):
    return [r for r in rows if all(r[k] == v for k, v in fields.items())]


def scored(rows):
    return [r for r in rows if r["status"] in ("submitted", "unsubmitted")]


def fraction(rows):
    valid = scored(rows)
    if not valid:
        return "no score" if rows else "untested"
    return f"{sum(r['success'] for r in valid)}/{len(valid)}"


def replies(runs):
    turns = [t for r in runs for t in r["turns"]]
    matched = sum(t["hit"] == t["label"] for t in turns)
    return dict(valid=len(turns), replies=len(turns),
                agreement=f"{100 * matched / len(turns):.1f}",
                calls=str(statistics.median(len(r["turns"]) for r in runs)))


def gpt_runs():
    gpt = read("gpt-panel-20261220")["attempts"]
    guided = read("gpt-guided-20261220")["attempts"]
    astra = read("gpt-astra-20261220")["attempts"]
    return gpt + select(astra, guided=False), guided + select(astra, guided=True)


def first_repeat(rows, tasks):
    checks = []
    group = []
    for task in tasks:
        for notes in (False, True):
            runs = select(rows, task=task, notes=notes, repeat=1)
            assert runs and len(scored(runs)) <= 1
            run = runs[-1]
            group.append(run)
            if run["status"] == "submitted":
                checks.append(f"{len(run['passed'])}/{len(run['required'])}")
            elif run["status"] == "unsubmitted":
                checks.append("N")
            else:
                checks.append("U" if run["requests"] else "P")
    return dict(checks=checks, replies=sum(r["replies"] for r in group),
                invalid=sum(r["invalid"] for r in group))


def comparison():
    base = read("screen-20261220/api-robots")["attempts"]
    lab = read("screen-20261220/api-paired")["attempts"]
    gpt, guided = gpt_runs()
    tasks = ["eds-point", "eds-area-maps", "sem-scan", "xrd-scan"]
    arms = ["transfer", "unscrew"]
    systems = []
    for m in read("screen-20261220/study-summary")["models"]:
        clicks = [fraction(select(base, model=m["id"], method="point", task=t)) for t in arms]
        goal = [fraction(select(lab, model=m["id"], task=t, notes=False)) for t in tasks]
        systems.append(dict(name=m["name"], client="screen", scores=clicks + goal))

    names = {"gpt-5.6-sol": "GPT-5.6 Sol", "gpt-5.6-terra": "GPT-5.6 Terra",
             "gpt-6.3-astra": "GPT-6.3 Astra", "skydive": "Skydive"}
    primary = read("curated-results")["primary"]
    for model, name in names.items():
        if model == "gpt-6.3-astra":
            lab_runs = read("astra-instruments-20261221")["attempts"]
            values = [fraction(select(lab_runs, task=t, notes=False)) for t in tasks]
        else:
            group, = select(primary, system=model)
            values = []
            for task in tasks:
                entry, = select(group["tasks"], task_id=task)
                values.append(f"{entry['successes']}/{entry['scored_attempts']}")
        if model == "skydive":
            clicks = []
            for task in ("autobio-tube_transfer", "autobio-screw_loosen"):
                runs = select(read("results")["robot_attempts"], task_id=task)
                assert len(runs) == 5
                clicks.append(f"{sum(bool(r['outcome']) for r in runs)}/{len(runs)}")
            systems.append(dict(name=name, client="freefall", scores=clicks + values))
        else:
            runs = select(gpt, model=model)
            steps = select(guided, model=model)
            pairs = [[fraction(select(runs, task=t, method=m)) for m in ("point", "label")]
                     for t in arms]
            robot = dict(tube=pairs[0], cap=pairs[1], **replies(runs))
            assisted = dict(cap=[fraction(select(steps, method=m)) for m in ("point", "label")],
                            **replies(steps))
            clicks = [pair[0] for pair in pairs]
            systems.append(dict(name=name, client="codex", scores=clicks + values, robot=robot, guided=assisted))
            if model == "gpt-6.3-astra":
                systems[-1]["instrument"] = first_repeat(lab_runs, tasks)
    return systems


def report():
    base, guide, lab = [read("screen-20261220/api-" + k)["attempts"]
                        for k in ("robots", "procedure", "paired")]
    gpt, guided = gpt_runs()
    tasks = ["eds-point", "eds-area-maps", "sem-scan", "xrd-scan"]
    print("System | Move tube | Remove cap | Point | Map | Microscope | Diffraction")
    for system in comparison():
        print(" | ".join([system["name"], *system["scores"]]))

    def outcomes(rows):
        return len(select(rows, status="submitted")), sum(r["success"] for r in rows)

    base += gpt
    guide += guided
    cap = select(base, task="unscrew")
    print("Nine systems on the shared panel")
    for group, name in [(select(base, task="transfer"), "transfer"),
                        (cap, "cap"), (guide, "cap with steps")]:
        counts = Counter()
        for point in select(group, method="point"):
            letter, = select(group, method="label", seed=point["seed"], model=point["model"])
            assert point["layout"] == letter["layout"]
            counts[bool(point["success"]), bool(letter["success"])] += 1
        print(name, "submitted and passed counts", outcomes(group),
              "outcome pairs (click, letter)", dict(counts))

    def first_open(rows, field):
        return sum((r["layout"].get(r["turns"][0][field]) or [None])[0] == "open_grippers"
                   for r in rows)

    assert (outcomes(cap), outcomes(guide)) == ((34, 3), (32, 27))
    for field in ("label", "hit"):
        print("First action Open grippers", field, "goal / with steps",
              first_open(cap, field), first_open(guide, field))
    valid = [t for r in base for t in r["turns"] if t["label"]]
    conflicts = sum(t["hit"] != t["label"] for t in valid)
    assert (conflicts, len(valid)) == (135, 653)
    print("Click missed the named button", conflicts, "of", len(valid))

    menu = re.findall(r'data-skill="([^"]+)"', (ROOT.parent / "unscrew.html").read_text())
    positions = set()
    for run in cap + guide:
        buttons = [v[0] for v in sorted(run["layout"].values(), key=lambda x: x[1][1])]
        assert sorted(buttons) == sorted(menu)
        positions.add(buttons.index("open_grippers") + 1)
    print("Position of Open grippers in the shuffled menus", sorted(positions))
    browser = select(read("results")["robot_attempts"], task_id="autobio-screw_loosen")
    matches = 0
    for run in browser:
        record = json.loads((ROOT.parent / run["record_url"]).read_text())
        matches += [t["action"] for t in record["history"]] == menu
    assert matches == len(browser) == 5
    print("Skydive cap runs matching the fixed menu in reading order", matches, "of", len(browser))
    print("Instrument runs for the first six models")
    for notes in (False, True):
        for t in tasks:
            print(t, "with notes" if notes else "goal", dict(Counter(
                r["status"] for r in select(lab, notes=notes, task=t))))
    paired = Counter((a["status"], b["status"]) for a in scored(select(lab, notes=False))
                     for b in scored(select(lab, model=a["model"], task=a["task"], notes=True)))
    assert len(scored(lab)) == 36 and outcomes(scored(lab)) == (9, 0)
    assert sum(paired.values()) == 15 and paired["unsubmitted", "unsubmitted"] == 11
    print("Instrument pairs (goal, with notes)", dict(paired))


if __name__ == "__main__":
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(comparison(), indent=2))
    else:
        report()
