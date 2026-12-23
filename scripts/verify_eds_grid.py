"""Compare pixel and integer-grid presses. Use --extract RUNS COUNTS POINTS for local data."""
import json
import sys
from pathlib import Path
from verify_eds_point import ROOT, PHASE, extract

data = ROOT / 'dist/research'
output = data / 'eds-grid-20261220.json'


def read(file):
    return json.loads(file.read_text())


def rounded(x, width, scale=1000):
    return round(round(x * scale / (width - 1)) * (width - 1) / scale)


def archived():
    folder = data / 'screen-20261220'
    models = {}
    for row in read(folder / 'api-paired.json')['attempts']:
        n = models.setdefault(row['model'], dict(clicks=0, point=0))
        for event in row['turns']:
            if event['action'] != 'click':
                continue
            assert all(float(event['params'][k]).is_integer() for k in ('x', 'y'))
            n['clicks'] += 1
            n['point'] += int(row['task'] == 'eds-point')
    boxes = set()
    hits = dict(match=0, wrong=0, miss=0)
    for row in read(folder / 'api-robots.json')['attempts']:
        boxes.update(tuple(rect) for _, rect in row['layout'].values())
        for turn in row['turns']:
            if not turn['label']:
                continue
            assert all(float(turn[k]).is_integer() for k in ('x', 'y'))
            hit = turn['hit']
            hits['match' if hit == turn['label'] else 'wrong' if hit else 'miss'] += 1
    for box in boxes:
        for j, dim in enumerate((1024, 640)):
            def inside(v):
                return box[j] <= v <= box[j+2]
            assert all(inside(i) == inside(rounded(i, dim)) for i in range(dim))
    return dict(instruments=models, robot=hits, distinctBoxes=len(boxes))


def audit(d):
    assert d['history'] == archived()
    views = read(data / 'eds-viewport-20261220.json')['views']
    counts = {(r['width'], r['scale']): r for r in d['counts']}
    assert len(counts) == len(d['counts']) == 12
    for width in (1280, 1024, 1440):
        view = views[str(width)]
        for scale in (500, 1000, 2000, 10000):
            r = counts[width, scale]
            assert r['height'] == view['vp']['height']
            assert r['eligible'] == view['summary']['total']
            assert r['unmapped'] == view['summary']['missing']
            mapped = r['eligible'] - r['unmapped']
            assert mapped - r['outside'] <= r['mappedInside'] <= mapped
            assert 0 <= r['recovered'] <= r['unmapped']
            total = r['change'] + r['loss'] + r['same']
            assert total <= r['mappedInside']
            assert total + r['recovered'] <= r['moved'] <= total + r['unmapped'] + r['outside']
            if scale >= 1000:
                assert not r['outside']
            if scale >= 2000:
                assert not r['moved']
    rows = {(r['block'], r['site']): r for r in d['controls']}
    assert len(rows) == len(d['controls']) == len({r['sha256'] for r in rows.values()}) == 36
    points = d['points']
    assert len(points) == 18
    for i, p in enumerate(points, 1):
        width = p['width']
        view = views[str(width)]
        assert p['height'] == view['vp']['height']
        x, y = p['x'], p['y']
        r = rows[1, i]
        assert all(rows[2, i][k] == v for k, v in r.items() if k not in ('sha256', 'block'))
        assert r['press'] == [x-round(view['frame']['x']), y-round(view['frame']['y'])+{1280:23,1024:49,1440:0}[width]]
        assert r['down'] == 'micrograph-canvas' and r['color'] == p['colors'][1]
        assert r['clicks'] == ['BODY','btn-label','close-area','btn-semiquant']
        assert r['passed'] == ['S1','S2','S3','S4']
        phase = PHASE.get(r['color'])
        assert r['curve'] == bool(phase)
        assert r['name'] == (str(phase) if phase else 'undefined')
        assert r['size'] == ([1652,678] if phase else None)
    for w in (1280,1024,1440):
        ids = [i for i, p in enumerate(points,1) if p['width'] == w]
        assert len(ids) == 6 and len({rows[1, i]['screen'] for i in ids}) == 1
        for cat in ('change','loss','same'):
            i,j = [i for i in ids if points[i-1]['kind'] == cat]
            a,b = points[i-1],points[j-1]
            assert (a['arm'], b['arm']) == ('pixel','grid')
            assert b['x'] == rounded(a['x'],w) and b['y'] == rounded(a['y'],a['height'])
            assert abs(b['x']-a['x']) == 1 and b['y'] == a['y']
            before, after = rows[1,i]['name'],rows[1,j]['name']
            assert before != 'undefined'
            assert cat == ('same' if before == after else 'loss' if after == 'undefined' else 'change')
    print('36 passes, 30 tables. All nine matched pairs repeat in reverse order.')
    print(d['history'])


if __name__ == '__main__':
    if sys.argv[1:2] == ['--extract']:
        runs, counts, points = map(Path, sys.argv[2:])
        d = dict(counts=read(counts), points=read(points), controls=extract(runs), history=archived())
        audit(d)
        output.write_text(json.dumps(d, indent=2)+'\n')
    else:
        audit(read(output))
