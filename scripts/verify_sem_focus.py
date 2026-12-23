"""Pair scan histories within each acquisition block. Uses only the Python standard library."""
from pathlib import Path
from statistics import mean
from itertools import combinations
import sys,json
path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'dist/research/sem-focus-20261220.json'
data=json.loads(path.read_text())
grid={(r['block'],r['arm']):r for r in data['runs']}
blocks=range(1,5)
assert len(data['runs'])==len(grid)==16
assert len({r['sha256'] for r in grid.values()})==16
for b,order in enumerate([[1,2,4,3],[2,3,1,4],[3,4,2,1],[4,1,3,2]],1):
    for j,k in enumerate(order,1):
        r=grid[b,k]
        assert r['order']==j
        assert r['plan']==[[None,.65],[None,.1],[.1,.65],[.65,.1]][k-1]
        assert [z['value'] for z in r['focus']]==[{None:140,.65:175,.10:27}[t] for t in r['plan']]
        assert r['coarse']==r['focus'][1]['value']
        assert r['neighbors']==(511*364+363*512)
        assert r['absolute_sum']/r['neighbors']==r['contrast']
        for event in ['quality','save']:
            q=r[event]
            score=100*(.45*(q['ssim_approx']+1)/2+.35*min(q['psnr']/40,1)+.20*min(q['sharpness_ratio'],1))
            # Components and total are independently rounded in the simulator.
            assert abs(q['score']-score)<.067
for k in blocks:
    rows=[grid[b,k] for b in blocks]
    print('Sequence',k,'S9',sum('S9' in r['passed'] for r in rows),'all',sum(len(r['passed'])==11 for r in rows))
    for key in ['contrast','gray','quality','save']:
        vals=[r[key]['score'] if key in ('quality','save') else r[key] for r in rows]
        print(key,mean(vals),min(vals),max(vals))
for a,c in [(1,2),(3,4),(1,3),(2,4)]:
    delta=[grid[b,a]['contrast']-grid[b,c]['contrast'] for b in blocks]
    print('difference',a,c,mean(delta),delta)
expected={(a,c) for a,c in combinations(sorted(grid),2) if a[0]==c[0] or a[1]==c[1]}
observed={(tuple(r['a']),tuple(r['c'])):r['mae'] for r in data['pairs']}
assert expected==set(observed) and len(data['pairs'])==48 and all(0<=x<=255 for x in observed.values())
for kind in ['repeat','history','endpoint']:
    vals=[v for ((b,k),(b2,k2)),v in observed.items() if kind==('repeat' if k==k2 else 'history' if k%2==k2%2 else 'endpoint')]
    print(kind,len(vals),min(vals),max(vals))
