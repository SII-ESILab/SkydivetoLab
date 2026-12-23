"""Check the held-out slot pairs and the locked separation prediction."""
import json, sys
from collections import Counter
from pathlib import Path

root=Path(__file__).resolve().parents[1]/'dist/research'
file=root/'lift-slots-20261220.json'
train=json.loads((root/'late-lift-20261220.json').read_text())['recovery']
fit=[r for r in train if r['kind']=='move' and r['delay']==150]
assert len(fit)==8
def passed(r):return r['events'][-2]['predicate']
def gap(r):return r['events'][3]['separation']
cut=(max(gap(r) for r in fit if passed(r))+min(gap(r) for r in fit if not passed(r)))/2
assert cut==6.7604365
def audit(rows,complete):
    states,arms,grid={},{},{}
    for r in rows:
        seed,cell,delay=r['seed'],r['cell'],r['delay']
        assert r['source_sha256']==fit[0]['source_sha256']
        sx,tx=((282,282),(318,318),(282,318),(318,282))[(seed-1701)%4]
        assert r['source']==[sx,(-128,-272)[cell//2]]
        assert r['target']==[tx,(128,272)[cell%2]]
        assert r['arm_sha256']==arms.setdefault(seed,r['arm_sha256'])
        ev=r['events']
        assert 'abort' not in r and not any(r['warnings']) and not ev[-1]['resets'],(seed,cell,delay)
        assert [e['skill'] for e in ev]==[e['skill'] for e in fit[0]['events']]
        assert ev[3]['steps']==ev[2]['steps']+delay
        assert 0<=r['contact']<=delay
        assert ev[3]['sim_s']==round(ev[2]['sim_s']+.002*delay,3)
        assert all(e['error'] is None for e in ev)
        assert ev[-2]['submitted'] and ev[-1]['steps']==ev[-2]['steps']+500
        for e in ev[-2:]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        grip=ev[2]['qpos_sha256']
        assert states.setdefault((seed,cell//2),grip)==grip
        if not delay:assert ev[3]['qpos_sha256']==grip
        grid[seed,cell,delay]=r
    assert len(grid)==len(rows)
    if complete:assert set(grid)=={(s,c,d) for s in range(1701,1709) for c in range(4) for d in [0,150]}
    print(len(grid),'runs',len(states),'grip states',len(arms),'arm starts')
    for cell in range(4):
        pairs=[(grid[s,cell,0],grid[s,cell,150]) for s in range(1701,1709) if (s,cell,0) in grid and (s,cell,150) in grid]
        assert all(a['events'][:3]==b['events'][:3] for a,b in pairs)
        print('cell',cell,'pairs',len(pairs),'passes',sum(passed(a) for a,b in pairs),sum(passed(b) for a,b in pairs))
    for i,j in [(0,3),(1,2)]:
        print(i,j,Counter((passed(grid[s,i,150]),passed(grid[s,j,150])) for s in range(1701,1709)
                          if (s,i,150) in grid and (s,j,150) in grid))
    test=[r for r in rows if r['delay']==150]
    matrix=Counter((passed(r),gap(r)<cut) for r in test)
    print('actual, prediction', matrix)
    for s in range(1701,1709):
        print(s,'errors', [r['cell'] for r in test if r['seed']==s and (gap(r)<cut)!=passed(r)])
    if complete:
        tp,tn=matrix[True,True],matrix[False,False]
        pos=sum(passed(r) for r in test)
        print('accuracy',(tp+tn)/len(test),'balanced',.5*(tp/pos+tn/(len(test)-pos)),'majority',max(pos,len(test)-pos)/len(test))
        print('changed on hold',sum(passed(r)!=r['events'][-1]['predicate'] for r in rows))
        origins={r['seed']:abs(r['source'][1]) for r in json.loads((root/'transfer-scenes-20261220.json').read_text())['records']}
        ycut=(max(origins[r['seed']] for r in fit if passed(r))+min(origins[r['seed']] for r in fit if not passed(r)))/2
        assert ycut==218
        print('retrospective source rule',sum((abs(r['source'][1])<ycut)==passed(r) for r in test))
        print('different predictions',sum((abs(r['source'][1])<ycut)!=(gap(r)<cut) for r in test))
        print('caps and bodies', [(r['seed'],r['cell'],gap(r)) for r in test if (gap(r)<cut)!=passed(r)])
        for a,b in [(0,3),(1,2)]:
            print('direct controls both passed',sum(passed(grid[seed,a,0]) and passed(grid[seed,b,0]) for seed in range(1701,1709)))
        for seed in range(1701,1709):
            a,b=grid[seed,1,150],grid[seed,2,150]
            delta=lambda r:tuple(y-x for x,y in zip(r['source'],r['target']))
            assert delta(a)==delta(b) and delta(a)[1]==400

if __name__=='__main__':
    if len(sys.argv)>1:
        folder=Path(sys.argv[1])
        rows=[json.loads(f.read_text()) for f in sorted((folder/'runs').glob('*.json'))]
        audit(rows,True)
        if '--export' in sys.argv:
            file.write_text(json.dumps(dict(cut=cut,runs=rows),separators=(',',':'))+chr(10))
    else:
        d=json.loads(file.read_text())
        assert d['cut']==cut
        audit(d['runs'],True)
