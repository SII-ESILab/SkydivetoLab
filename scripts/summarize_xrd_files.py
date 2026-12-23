from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image
from verify_xrd_exports import settings

import sys

J=Path(sys.argv[1])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
out=[]
profiles={}
for f in sorted([*J.glob('trials/*/record.json'),*J.glob('extension/trials/*/record.json')]):
 d=f.parent
 side=read(d/'trial.json')
 r=read(f)
 spec=settings(r)
 assert side['file'].endswith('.jpg')
 img=d/'pattern.bin'
 with Image.open(img) as im:
  assert im.format=='PNG' and im.size==(1010,550)
  arr=np.asarray(im.convert('RGB'))
 rgb=hashlib.sha256(arr.tobytes()).hexdigest()
 # Strong blue pixels above the baseline inside the plot. Downsample to 112 bins for display.
 a=arr[20:500,86:982,:].astype(int)
 m=(a[:,:,2]-a[:,:,0]>35)
 assert m.sum()>200 and m.any(axis=1).sum()>100
 profile=(480-np.where(m,np.arange(480)[:,None],480).min(axis=0)).reshape(112,8).max(axis=1).tolist()
 profiles[rgb]=profile
 events=r['upstream']['steps']
 assert [s['subtask_id'] for s in events if s['subtask_id']!='S4']==['S1','S2','S2a','S3','S5','S6','S7','S8']
 flags=[s for s in events if s['subtask_id']=='S4']
 q={k:side[k] for k in ['block','id','arm']}
 q.update(settings=spec,before=[s['state_snapshot']['start_angle'] for s in flags],buttons=[s['target']['dom_selector'] for s in flags],
          scan=next(s['state_snapshot'] for s in events if s['subtask_id']=='S7'),
          save=next(s['state_snapshot'] for s in events if s['subtask_id']=='S8'),
          record=sha(f),file=sha(img),rgb=rgb,size=img.stat().st_size,blue=int(m.sum()),
          passed=r['evaluation']['passed'],success=r['evaluation']['success'])
 out.append(q)
assert len(out)==36
for r in out:
 ref=next(q for q in out if q['id']==r['id'] and q['block']==r['block'] and q['arm']=='omit')
 r['same_bytes']=r['file']==ref['file']
 r['same_pixels']=r['rgb']==ref['rgb']
print(json.dumps(dict(runs=out,profiles=profiles),indent=2))
