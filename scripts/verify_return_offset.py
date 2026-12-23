"""Check command offsets against each other and the earlier exact returns."""
from pathlib import Path
from statistics import median
import json,sys

base=Path(__file__).resolve().parents[1]/'dist/research'
out=base/'return-offset-20261220.json'
offsets=[-3,0,3]

def audit(rows,partial=False):
    known={}
    for study in ('return-window','regrip'):
        for r in json.loads((base/(study+'-20261220.json')).read_bytes())['runs']:
            if r['mode']=='recenter' and r['delay']>=200 and 'variant' not in r:
                known[r['seed'],r['delay']]=r
    assert len(known)==32
    by={}
    for r in rows:
        key=r['seed'],r['delay']
        old=known[key]
        k=r['offset']
        assert k in offsets and (key,k) not in by
        assert all(r[t]==old[t] for t in ['mode','source_sha256','arm_sha256','source','target','repair_steps'])
        events=r['events']
        assert events[:4]==old['events'][:4] and events[4]['steps']==old['events'][4]['steps']
        assert not any(r['warnings']) and 'abort' not in r and not any(e['error'] or e['resets'] for e in events)
        assert events[-2]['submitted'] and events[-1]['steps']-events[-2]['steps']==500
        assert [e['skill'] for e in events]==[e['skill'] for e in old['events']]
        for e in events[-2:]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        if not k:
            assert events==old['events'] and r['ratio']==1
        assert abs(r['residual'])<=r['after_mm']+1e-6
        by[key,k]=r
    if not partial:
        assert len(by)==96
    result=[]
    for start in (2101,2201):
        for d in (200,225):
            group=[]
            for seed in range(start,start+8):
                if not all(((seed,d),k) in by for k in offsets): continue
                rs=[by[(seed,d),k] for k in offsets]
                assert len({r['duration'] for r in rs})==1
                assert rs[0]['residual']<rs[1]['residual']<rs[2]['residual']
                group.append(dict(seed=seed,passed=[r['events'][-2]['predicate'] for r in rs],
                    held=[r['events'][-1]['predicate'] for r in rs],
                    residual=[round(r['residual'],4) for r in rs],
                    gap=[r['events'][4]['separation'] for r in rs],
                    pads=[r['events'][4]['pads'] for r in rs],
                    height=[r['events'][-2]['height'] for r in rs]))
            if not group: continue
            print(start,d*2,len(group),'past / center / short')
            for name,fn in [('passed',sum),('held',sum),('residual',median),('gap',median)]:
                print(name,[round(fn(vals),3) for vals in zip(*(g[name] for g in group))])
            for j in [0,2]:
                diff=[g['passed'][j]-g['passed'][1] for g in group]
                print(offsets[j],'gains and losses',diff.count(1),diff.count(-1))
            result.append(dict(start=start,ms=d*2,matched=group))
    return result

if __name__=='__main__':
    if len(sys.argv)>1:
        raw=[json.loads(p.read_bytes()) for p in sorted((Path(sys.argv[1])/'runs').glob('*.json'))]
        summary=audit(raw,'--partial' in sys.argv)
        if '--export' in sys.argv:
            assert '--partial' not in sys.argv
            out.write_text(json.dumps(dict(runs=raw,groups=summary),separators=(',',':'))+'\n')
    else:
        data=json.loads(out.read_bytes())
        assert audit(data['runs'])==data['groups']
