import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from hashlib import sha256
from statistics import mean
from itertools import combinations
base=Path(sys.argv[1]).resolve()
orders=[[1,2,4,3],[2,3,1,4],[3,4,2,1],[4,1,3,2]]
grid={}
images={}
for b,order in enumerate(orders,1):
    for i,k in enumerate(order,1):
        p=base/'runs'/f'{b}-{k}'
        r=json.loads((p/'record.json').read_text())
        assert r['block']==b and r['arm']==k
        rec=json.loads((p/'submission.json').read_text())
        steps=rec['upstream']['steps']
        assert steps[-1]['subtask_id']=='S11' and steps[-1]['state_snapshot']['last_scan_mode']=='scan1'
        assert r['scan']==r['save']
        sc=r['save']
        assert sc['placed'] and not sc['open'] and sc['on'] and sc['idx']==1 and sc['contrast']==175
        assert r['plan']==[[None,.65],[None,.1],[.1,.65],[.65,.1]][k-1]
        assert r['focus'][1]['value']==sc['coarse']
        assert any(s['subtask_id']=='S5' and s['target']['text']=='WOOD' for s in steps)
        history=[s.get('image_quality') for s in steps if s['subtask_id']=='S9' and s.get('image_quality')]
        fp=p/'image.bin'
        with Image.open(fp) as im:
            assert im.format=='PNG' and im.size==(1024,726)
            full=np.asarray(im.convert('L'),dtype=np.int16)
        # Equal margins of floor(dimension/4) pixels.
        a=full[181:-181,256:-256]
        y,x=[np.abs(np.diff(a,axis=axis)) for axis in (0,1)]
        n=x.size+y.size
        t=int(x.sum()+y.sum())
        passed=rec['evaluation']['passed']
        row=dict(block=b,arm=k,order=i,plan=r['plan'],focus=r['focus'],coarse=sc['coarse'],gray=float(full.mean()),absolute_sum=t,neighbors=n,contrast=t/n,passed=passed,
                 quality=history[-1] if history else None,save=steps[-1].get('image_quality'),sha256=sha256(fp.read_bytes()).hexdigest())
        grid[b,k]=row
        images[b,k]=full
        print(b,k,sc['coarse'],len(passed),'S9' in passed,round(t/n,3),row['quality'] and row['quality'].get('score'),row['save'] and row['save'].get('score'))
pairs=[]
for a,c in combinations(sorted(grid),2):
    if a[0]==c[0] or a[1]==c[1]:
        pairs.append(dict(a=a,c=c,mae=float(np.abs(images[a]-images[c]).mean())))
(base/'metrics.json').write_text(json.dumps(dict(runs=list(grid.values()),pairs=pairs),indent=2))
