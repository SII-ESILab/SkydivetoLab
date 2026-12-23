"""Evaluate visible pre-lift feedback with disjoint arm starts."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys
root=Path(__file__).resolve().parents[1]/'dist/research'
out=root/'visible-feedback-20261220.json'
train=[(s,d) for s in [*range(2101,2109),*range(2201,2209)] for d in [200,225]]
test=[(s,d) for s in [*range(2301,2309),*range(2401,2417)] for d in [200,225]]
sets=['screen_change','slot_change','screen_static','slot_static']

def extract(folder,partial=False):
    import numpy as np
    from PIL import Image
    keys=[k for k in train+test if (folder/'runs'/'{}-{}.json'.format(*k)).exists()]
    assert keys[:32]==train and (partial or keys==train+test)
    rows=[json.loads((folder/'runs'/'{}-{}.json'.format(*k)).read_bytes()) for k in keys]
    for view in ['screen','slot']:
        def image(r,stage):
            name=stage+'-'+view
            path=folder/'frames'/f"{r['seed']}-{r['delay']}-{name}.png"
            a=np.asarray(Image.open(path))
            assert a.shape==(522,696,3) and sha256(a.tobytes()).hexdigest()==r['frames'][name]
            return a.reshape(-1).astype('int16')
        ref=np.stack([image(r,'recenter') for r in rows[:32]])
        diff=ref-np.stack([image(r,'grip_tube') for r in rows[:32]])
        for kind,arr in [('change',diff),('static',ref)]:
            # Only training-constant entries are split off. Restore their common contribution.
            mask=arr.max(0)!=arr.min(0)
            varying=arr[:,mask].astype('float64')
            fixed=arr[0,~mask].astype('float64')
            norms=(varying**2).sum(axis=1)
            for r in rows[32:]:
                vec=image(r,'recenter')
                if kind=='change':vec-=image(r,'grip_tube')
                q=vec[mask].astype('float64')
                constant=((fixed-vec[~mask])**2).sum()
                dist=(norms+(q*q).sum()+constant-2*(varying@q)).astype('int64')
                assert np.min(dist)>=0
                if r is rows[32:]:
                    for i in [0,1,31]:
                        assert dist[i]==((arr[i].astype('int32')-vec)**2).sum()
                r[view+'_'+kind]=dist.tolist()
    return rows

def audit(rows,partial=False):
    past=json.loads((root/'return-offset-20261220.json').read_bytes())['runs']
    direct=json.loads((root/'gap-feedback-20261220.json').read_bytes())['runs']
    base={(r['seed'],r['delay']):r for r in past if r['offset']==0}
    by={(r['seed'],r['delay'],r['branch']):r for r in direct}
    keys=[(r['seed'],r['delay']) for r in rows]
    assert keys==[k for k in train+test if k in keys] and keys[:32]==train and (partial or keys==train+test)
    for r,k in zip(rows,keys):
        ref=base[k] if k in train else by[(*k,'direct')]
        for j in [2,4]:
            e=ref['events'][j]
            assert e['qpos_sha256']==r['states'][e['skill']]
    labels=[not base[k]['events'][-2]['predicate'] for k in train]
    cases=[]
    for r,k in zip(rows[32:],keys[32:]):
        pair=[by[(*k,b)] for b in ['direct','move','wait']]
        passed=[a['events'][-2]['predicate'] for a in pair]
        flags={'never':False,'always':True,'state':pair[0]['flag'],'failure_known':not passed[0]}
        for name in sets:
            assert len(r[name])==len(train)
            nearest=sorted(range(32),key=lambda i:(r[name][i],train[i]))[:3]
            flags[name]=sum(labels[i] for i in nearest)>=2
        cases.append(dict(seed=k[0],ms=2*k[1],flags=flags,passed=passed,delay=2*pair[1]['added']))
    for start,stop in [(2301,2309),(2401,2417),(2301,2417)]:
        samples=[r for r in cases if start<=r['seed']<stop]
        if not samples:continue
        print(start,stop-1,'n',len(samples))
        for name in flags:
            c=Counter()
            for v in samples:
                p=v['flags'][name]
                a,b,w=v['passed']
                c.update(tp=int(p and not a),fp=int(p and a),fn=int(not p and not a),tn=int(not p and a),
                         moved=int(b if p else a),wait=int(w if p else a),ms=v['delay']*int(p),
                         gains=int(p and b and not a),losses=int(p and a and not b))
            print(name,dict(c))
    return cases

if __name__=='__main__':
    if len(sys.argv)>1:
        partial='--partial' in sys.argv
        rows=extract(Path(sys.argv[1]),partial)
        cases=audit(rows,partial)
        if '--export' in sys.argv:
            assert not partial
            out.write_text(json.dumps(dict(frames=rows,decisions=cases),indent=1)+'\n')
    else:
        data=json.loads(out.read_bytes())
        assert audit(data['frames'])==data['decisions']
