"""Replay the three GPT configurations on the shared panel, holding replies fixed."""
import gc
from hashlib import sha256
import json
from pathlib import Path
import sys

from replay_dispatch import ROOT, actions, simulate


def main(destination):
    directory = Path(destination).resolve()
    directory.mkdir(exist_ok=True)
    for name in ("gpt-panel-20261220", "gpt-guided-20261220", "gpt-astra-20261220"):
        content = (ROOT / "dist/research" / (name + ".json")).read_bytes()
        for index, run in enumerate(json.loads(content)["attempts"]):
            if (directory.parent / "STOP").exists():
                return
            path = directory / f"{name}-{index:02d}.json"
            if path.exists():
                assert json.loads(path.read_text())["sha256"] == sha256(content).hexdigest()
                continue
            results = {}
            cache = {}
            for method in ("point", "label"):
                schedule = tuple(actions(run, method))
                if schedule not in cache:
                    cache[schedule] = simulate(run, schedule)
                    gc.collect()
                results[method] = cache[schedule]
            observed = results[run["method"]]
            assert observed["submitted"] and run["status"] == "submitted"
            assert observed["success"] == run["success"]
            assert [e["skill"] for e in observed["events"] if not e["error"]] == run["executed"]
            record = dict(source=name, index=index, sha256=sha256(content).hexdigest(),
                          results=results, simulations=len(cache))
            path.with_suffix(".tmp").write_text(json.dumps(record, indent=2) + "\n")
            path.with_suffix(".tmp").replace(path)
            print(path.name, run["method"], *(int(results[m]["success"]) for m in results), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
