"""Check direct and counterfactual branches against each online decision."""
from collections import Counter
from pathlib import Path
import json,sys
import verify_gap_feedback as gap
from verify_visible import root,train
read=lambda f:json.loads(f.read_bytes())
out=root/'prospective-20261220.json'
prior=read(root/'return-offset-20261220.json')['runs']
labels={(r['seed'],r['delay']):not r['events'][-2]['predicate'] for r in prior if r['offset']==0}
assert sorted(labels)==train
def audit(rows,partial=False):
    trials=[(seed,(200,225)[(seed+k)%2]) for k in range(2) for seed in range(2501,2517)]
    assert [(r['seed'],r['delay']) for r in rows]==[k for k in trials if any((r['seed'],r['delay'])==k for r in rows)]
    assert partial or len(rows)==32
    verified=gap.audit([x for r in rows for x in r['runs']],partial=partial,starts_by_group=[range(2501,2517)])[0]['cases']
    assert len(verified)==len(rows)
    seen={r['arm_sha256'] for r in prior+read(root/'gap-feedback-20261220.json')['runs']}
    stats=Counter()
    by_seed=Counter()
    for r in rows:
        orig,other,wait=r['runs']
        z=r['dist']
        assert len(z)==32 and all(type(v)==int and v>=0 for v in z)
        nearest=sorted(range(len(z)),key=lambda i:(z[i],train[i]))[:3]
        trigger=sum(labels[train[i]] for i in nearest)>=2
        assert r['branch']==orig['branch']==('move' if trigger else 'direct')
        assert other['branch']==('direct' if trigger else 'move') and wait['branch']=='wait'
        assert all(x['seed']==r['seed'] and x['delay']==r['delay'] and x['arm_sha256'] not in seen for x in r['runs'])
        assert len(r['frames'])==2 and all(len(bytes.fromhex(h))==32 for h in r['frames'])
        p={x['branch']:x['events'][-2]['predicate'] for x in r['runs']}
        a,b,w=[int(p[i]) for i in gap.branches]
        chosen=int(p[r['branch']])
        by_seed[r['seed']]+=chosen-a
        stats.update(n=1,online=chosen,direct=a,move=b,wait=w,select_wait=w if trigger else a,
                     triggers=int(trigger),tp=int(trigger and not a),fp=trigger*a,
                     gains=int(chosen>a),losses=int(chosen<a),flips=sum(x['events'][-2]['predicate']!=x['events'][-1]['predicate'] for x in r['runs']),
                     ms=2*orig['added'],always_ms=2*wait['added'])
    print('Online',dict(stats),'paired change by start',dict(Counter(by_seed.values())))
    return dict(stats)
if __name__=='__main__':
    if len(sys.argv)==1:
        data=read(out)
        assert audit(data['rows'])==data['stats']
    else:
        d=Path(sys.argv[1])/'runs'
        rows=[]
        for k in range(2):
            for seed in range(2501,2517):
                delay=(200,225)[(seed+k)%2]
                stem=f'{seed}-{delay}-'
                files=[d/(stem+str(j)+'.json') for j in range(3)]
                if not all(f.exists() for f in files):continue
                path=d/(stem+'decision.json')
                assert path.stat().st_mtime_ns<=files[0].stat().st_mtime_ns
                rows.append(dict(**read(path),runs=list(map(read,files))))
        partial='--partial' in sys.argv
        stats=audit(rows,partial)
        if '--export' in sys.argv:
            assert not partial
            out.write_text(json.dumps(dict(stats=stats,rows=rows),separators=(',',':'))+'\n')
