"""Check matched control commands across four interruption times."""
from pathlib import Path
from statistics import median
import json, sys

MODES = ('immediate','wait','recenter')
DELAYS = (150,175,200,225)


def check(rows, partial=False):
    grid, arms, prefixes = {}, {}, {}
    outcomes = []
    for r in rows:
        s,t,m = r['seed'],r['delay'],r['mode']
        assert s in range(2101,2109) and t in DELAYS and m in MODES
        assert (s,t,m) not in grid and r['source_sha256']==rows[0]['source_sha256']
        assert r['source']==[318,-200] and r['target']==[282,200] and r['cell']==4
        assert arms.setdefault(s,r['arm_sha256'])==r['arm_sha256']
        a = r['events']
        assert prefixes.setdefault(s,a[:3])==a[:3]
        assert a[3]['skill']=='prefix' and a[3]['steps']-a[2]['steps']==t
        assert not any(r['warnings']) and not any(e['error'] or e['resets'] for e in a)
        assert 'abort' not in r and a[-2]['submitted'] and a[-1]['steps']-a[-2]['steps']==500
        for e in a[-2:]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        if m!='immediate':
            assert a[4]['skill']==m and a[4]['steps']-a[3]['steps']==r['repair_steps']>0
        else:
            assert r['repair_steps']==0 and r['before_mm']==r['after_mm']
        grid[s,t,m] = r
    for t in DELAYS:
        matched = []
        for s in range(2101,2109):
            if partial and any((s,t,m) not in grid for m in MODES):
                continue
            triple = [grid[s,t,m] for m in MODES]
            a,b,c = triple
            assert a['events'][:4]==b['events'][:4]==c['events'][:4]
            assert a['before_mm']==b['before_mm']==c['before_mm']
            assert a['contact']==b['contact']==c['contact']
            assert b['repair_steps']==c['repair_steps']
            assert len({tuple(e['skill'] for e in r['events'][4+(r['mode']!='immediate'):]) for r in triple})==1
            matched.append(dict(seed=s, contacts=a['contact'], added_ms=2*b['repair_steps'],
                            passed=[r['events'][-2]['predicate'] for r in triple],
                            held=[r['events'][-1]['predicate'] for r in triple],
                            gap=[r['events'][4 if r['repair_steps'] else 3]['separation'] for r in triple],
                            offset=[r['after_mm'] for r in triple]))
        if not matched:
            continue
        outcomes.append(dict(ms=2*t,matched=matched))
        print(2*t,'ms, triples',len(matched),'Lift / Hold / Return')
        for metric in ('passed','held','gap','offset'):
            fn = sum if metric in ('passed','held') else median
            print(metric,*[round(fn(v),3) for v in zip(*(i[metric] for i in matched))])
        print('flips',sum(x!=y for i in matched for x,y in zip(i['passed'],i['held'])))
        for k in (1,0):
            d = [i['passed'][2]-i['passed'][k] for i in matched]
            print('vs', MODES[k], 'gained',d.count(1),'lost',d.count(-1))
    if not partial:
        assert len(grid)==96 and len(set(arms.values()))==8
    report(rows)
    return outcomes


def report(rows):
    from collections import Counter
    from verify_interior import cuts
    failed=[]
    for mode in MODES:
        a=[r for r in rows if r['mode']==mode]
        if not a: continue
        print(mode, 'pre-lift gap rule',cuts['gap'])
        counts=Counter()
        for r in a:
            pre=r['events'][3 if mode=='immediate' else 4]
            end=r['events'][-2]
            counts[pre['separation']<cuts['gap'],end['predicate']]+=1
            if not end['predicate'] and mode=='recenter':
                failed.append((r['seed'],r['delay']*2,r['after_mm'],pre['separation'],pre['pads'],end['body_xy'],end['height']))
        print('predicted, actual',dict(counts))
    if failed:
        print('Return misses. seed, ms, offset, gap, pads, horizontal error, height')
        for row in failed: print(*(round(v,3) for v in row))
    print('Paired 400 to 450 ms after Return')
    for seed in range(2101,2109):
        matches=sorted([r for r in rows if r['mode']=='recenter' and r['seed']==seed and r['delay']>=200],key=lambda r:r['delay'])
        if len(matches)==2: print(seed,*[int(r['events'][-2]['predicate']) for r in matches])


if __name__=='__main__':
    path=Path(__file__).resolve().parents[1]/'dist/research/return-window-20261220.json'
    if len(sys.argv)==1:
        data=json.loads(path.read_bytes())
        assert check(data['runs'])==data['outcomes']
    else:
        rows=[json.loads(f.read_bytes()) for f in sorted((Path(sys.argv[1])/'runs').glob('*.json'))]
        summary=check(rows,'--partial' in sys.argv)
        if '--export' in sys.argv:
            assert '--partial' not in sys.argv
            path.write_text(json.dumps(dict(runs=rows,outcomes=summary),separators=(',',':'))+'\n')

