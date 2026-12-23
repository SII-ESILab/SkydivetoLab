"""Audit the first returned turn of each paired run and all later frames."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PAIRED = ROOT / 'dist/research/screen-20261220/api-paired.json'
AUDIT = ROOT / 'dist/research/startup-20261220.json'


def measure(file):
    from PIL import Image, ImageStat
    with Image.open(file) as screen:
        assert screen.size == (1280, 900)
        full = screen.convert('L')
        inner = full.crop((4, 4, 1276, 896))
        hist = inner.histogram()
        return dict(sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                    sd=round(ImageStat.Stat(full).stddev[0], 4),
                    interior_sd=round(ImageStat.Stat(inner).stddev[0], 4),
                    dominant_fraction=round(max(hist) / sum(hist), 6))


def collect(attempts, directory):
    rows = []
    for r in attempts:
        folder = directory / f"{r['cell']:02d}" / r['attempt_id']
        frames = []
        for t in r['turns']:
            f = measure(folder / f"frame-{t['turn']-1:03d}.png")
            assert f['sha256'] == t['frame_sha256']
            frames.append(f)
        rows.append(dict(cell=r['cell'], setup=measure(folder/'setup.png'), frames=frames))
    return rows


def check(attempts, rows):
    assert len(attempts) == len(rows) == 44
    counts = Counter()
    for r, obs in zip(attempts, rows):
        assert r['cell'] == obs['cell']
        assert obs['setup']['sd'] > 8
        frames = obs['frames']
        assert [f['sha256'] for f in frames] == [t['frame_sha256'] for t in r['turns']]
        for i, f in enumerate(frames):
            counts['total frames'] += 1
            if f['interior_sd'] <= 8:
                counts['low contrast frames'] += 1
                if i > 0:
                    counts['later low contrast'] += 1
        first = frames[0]
        if first['interior_sd'] <= 8:
            counts['low first'] += 1
            counts[r['task']] += 1
            counts[r['status']] += 1
            counts[r['turns'][0]['action']] += 1
            counts['whole screen above 8'] += int(first['sd'] > 8)
            counts['dominant gray > 99.9%'] += int(first['dominant_fraction'] > .999)
            counts['second above 8'] += int(len(frames) > 1 and frames[1]['interior_sd'] > 8)
    assert sum(obs['setup']['interior_sd'] <= 8 for obs in rows) == 37
    assert counts['total frames'] == 1405
    assert counts['low contrast frames'] == counts['low first'] == 29
    assert counts['whole screen above 8'] == counts['dominant gray > 99.9%'] == 29
    assert counts['second above 8'] == 29
    assert counts['submitted'] == 4 and counts['unsubmitted'] == 19
    eligible = Counter((r['model'], r['task']) for r, obs in zip(attempts, rows)
                       if r['status'] in ('submitted', 'unsubmitted')
                       and obs['frames'][0]['interior_sd'] > 8)
    assert list(eligible.values()).count(2) == 1
    print(counts)


if __name__ == '__main__':
    attempts = [v for v in json.loads(PAIRED.read_text())['attempts'] if v['turns']]
    if len(sys.argv) == 3:
        rows = collect(attempts, Path(sys.argv[1]))
        Path(sys.argv[2]).write_text(json.dumps(rows, separators=(',', ':')) + '\n')
    else:
        rows = json.loads(AUDIT.read_text())
    check(attempts, rows)
