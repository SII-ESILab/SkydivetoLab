"""Audit coordinate units independently of model access. Python standard library."""
import collections
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'dist/research'


def read(path):
    return json.loads(path.read_bytes())


def decode(layout, x, y, units, affine=None):
    if units == 'normalized':
        x, y = round(x*1023/1000), round(y*639/1000)
    elif units == 'affine':
        intercept, slope = affine
        x, y = round(x*1023/1000), round(intercept+slope*y)
    else:
        assert units == 'pixels'
    return next((k for k, (_, (l, t, r, b)) in layout.items()
                 if l<=x<=r and t<=y<=b), None)


def fit(rows):
    n = len(rows)
    xs = [t['y'] for _, t in rows]
    ys = [sum(r['layout'][t['label']][1][1::2])/2 for r,t in rows]
    mx, my = sum(xs)/n, sum(ys)/n
    slope = sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
    return my-slope*mx, slope


def historical(root=ROOT):
    base, sop = [read(root/'screen-20261220'/f'api-{k}.json')['attempts']
                 for k in ['robots','procedure']]
    scores = {}
    for model in dict.fromkeys(r['model'] for r in base):
        def valid(data):
            return [(r,t) for r in data if r['model']==model for t in r['turns'] if t['label']]
        train = valid(base)
        params = {s:fit([(r,t) for r,t in train if r['seed']!=s]) for s in (211,212)}
        scores[model] = {'fits_by_test_seed':params}
        for key, rows in [('baseline',train), ('procedure',valid(sop))]:
            seen = set()
            series = collections.defaultdict(list)
            for r, t in rows:
                coords = t['x'], t['y']
                norm, pix, aff = [decode(r['layout'],*coords,u,params[r['seed']])
                                  for u in ('normalized','pixels','affine')]
                assert norm == t['hit']
                flags = [int(hit==t['label']) for hit in (norm,pix,aff)]
                series['all'].append(flags)
                series[str(r['seed'])].append(flags)
                if t['turn']==1:
                    series['turn1'].append(flags)
                marker = r['cell'], *coords
                if marker not in seen:
                    series['unique_xy_per_run'].append(flags)
                    seen.add(marker)
            scores[model][key] = {k:dict(zip(('n','normalized','pixels','affine'),
                                            [len(v),*map(sum,zip(*v))])) for k,v in series.items()}
    return scores


def match(board, response, units):
    if response is None:
        return None
    x, y = response['x'], response['y']
    assert type(x) is int and type(y) is int and response['button'] in board
    w,h = (1023,639) if units=='pixels' else (1000,1000)
    assert 0<=x<=w and 0<=y<=h
    return decode(board,x,y,units)


def verify(root=ROOT):
    data = root/'coordinates-20261220'
    screens = read(data/'screens.json')
    transfer = read(data/'transfer.json')
    hist = historical(root)
    saved = read(data/'historical.json')
    assert saved.keys() == hist.keys()
    for model, record in hist.items():
        ref = saved[model]
        for condition in ('baseline', 'procedure'):
            assert record[condition] == ref[condition]
        for seed, pair in record['fits_by_test_seed'].items():
            expected = ref['fits_by_test_seed'][str(seed)]
            assert len(expected) == 2
            assert all(math.isclose(x, y, abs_tol=1e-8) for x, y in zip(pair, expected))
    boards=screens['layouts']
    for run in read(root/'screen-20261220/api-robots.json')['attempts']:
        assert boards[run['task']+str(run['seed'])]==run['layout']
    models=list(screens['settings'])
    assert len(models)==3 and screens['settings']==transfer['settings']
    assert screens['prompts']=={'normalized':transfer['baseline_prompt'],'pixels':transfer['pixel_prompt']}
    marks=collections.defaultdict(dict)
    frames=collections.defaultdict(set)
    for i,r in enumerate(screens['rows']):
        assert i==r['cell'] and r['status']=='response'
        assert r['scene'] in (211,212) and r['menu'] in (211,212)
        assert (r['task'],r['stage']) in [('transfer',3),('transfer',6),('unscrew',4),('unscrew',6)]
        board=boards[r['task']+str(r['menu'])]
        assert board[r['target']][0]==r['skill']
        key=(r['task'],r['stage'],r['scene'],r['menu'])
        frames[key].add(r['sha256'])
        reply=r['answer']
        group=marks[r['model'],r['units']]
        assert key not in group
        group[key]=(match(board,reply,r['units'])==r['target'],
                    bool(reply and reply['button']==r['target']),r['tokens'])
    assert len(screens['rows'])==96 and len(frames)==16 and len(marks)==6
    assert all(len(v)==1 for v in frames.values())
    assert len(set.union(*frames.values()))==16
    follow={}
    for i,r in enumerate(transfer['rows']):
        assert r['cell']==i and (r['task'],r['seed'],r['menu'],r['method'])==('transfer',213,211,'point')
        assert r['requests']==len(r['turns'])<=14
        for j,t in enumerate(r['turns']):
            got=match(boards['transfer211'],t['answer'],r['units'])
            assert t['turn']==j+1 and got==t['hit']
            assert t['action']==(boards['transfer211'][got][0] if got else None)
        assert [v['skill'] for v in r['executed']]==[t['action'] for t in r['turns'] if t['action'] and t['feedback']==t['action']]
        assert r['success']==bool(r['status']=='submitted' and r['executed'][-1]['passed'])
        follow[r['model'],r['units']]=r
    assert len(transfer['rows'])==len(follow)==6
    for m in models:
        print(m)
        for unit in ['normalized','pixels']:
            g=marks[m,unit]
            assert set(g)==set(frames)
            s=follow[m,unit]
            print(' ',unit,'points / letters / screen tokens',tuple(map(sum,zip(*g.values()))),
                  'transfer',s['status'],s['success'],s['requests'],sum(t['tokens'] for t in s['turns']))
        a,b=(marks[m,u] for u in ('normalized','pixels'))
        print('  paired hits (normalized, pixels)',dict(collections.Counter((a[k][0],b[k][0]) for k in frames)))
    print('All screen pairs, geometry and pilot outcomes verified.')


if __name__ == '__main__':
    verify()
