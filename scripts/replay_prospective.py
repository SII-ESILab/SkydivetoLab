from pathlib import Path
import json,sys,hashlib,gc
import numpy as np
from PIL import Image
import replay_recenter as rr
import mujoco as mj
from verify_visible import root,train
D=Path(sys.argv[1]).resolve()
L=Path(sys.argv[2]).resolve()
(D/'runs').mkdir(exist_ok=True,parents=True)
assert mj.__version__=='3.3.0'
orig=mj.MjSpec.compile
def compile_arena(self):
    self.memory=64*1024**2
    return orig(self)
mj.MjSpec.compile=compile_arena
records=json.loads((root/'visible-feedback-20261220.json').read_bytes())['frames'][:32]
changed=[]
def rgb(k,event):
    a=np.array(Image.open(L/'frames'/f'{k[0]}-{k[1]}-{event}-screen.png'))
    local=json.loads((L/'runs'/f'{k[0]}-{k[1]}.json').read_bytes())
    original=records[train.index(k)]
    digest=hashlib.sha256(a.tobytes()).hexdigest()
    assert local['states']==original['states'] and digest==local['frames'][event+'-screen']
    if digest!=original['frames'][event+'-screen']:changed.append((k,event))
    return a.astype('int16')
library=np.stack([rgb(k,'recenter')-rgb(k,'grip_tube') for k in train])
print('Training frames differing from original render:',len(changed),flush=True)
past=json.loads((root/'return-offset-20261220.json').read_bytes())['runs']
labels={(r['seed'],r['delay']):not r['events'][-2]['predicate'] for r in past if r['offset']==0}
class Camera(rr.Track):
    def checkpoint(self,skill):
        if skill in ('grip_tube','recenter'):
            im=Image.fromarray(self.render()).resize((696,522),Image.Resampling.LANCZOS)
            frames[skill]=np.array(im)
        return super().checkpoint(skill)
def decide():
    a,b=frames['grip_tube'],frames['recenter']
    q=b.astype('int16')-a
    dist=[int(((x.astype('int32')-q)**2).sum()) for x in library]
    nearest=sorted(range(32),key=lambda i:(dist[i],train[i]))[:3]
    branch='move' if sum(labels[train[i]] for i in nearest)>=2 else 'direct'
    rec=dict(seed=seed,delay=delay,frames=[hashlib.sha256(x.tobytes()).hexdigest() for x in (a,b)],dist=dist,branch=branch)
    if path.exists():assert json.loads(path.read_bytes())==rec
    else:path.write_text(json.dumps(rec)+'\n')
    return branch
base=rr.Track
for k in range(2):
    for seed in range(2501,2517):
        delay=(200,225)[(seed+k)%2]
        name=f'{seed}-{delay}'
        path=D/'runs'/f'{name}-decision.json'
        for j in range(3):
            if (D/'STOP').exists():sys.exit()
            dest=D/'runs'/f'{name}-{j}.json'
            if dest.exists():continue
            frames={}
            rr.Track=Camera if j==0 else base
            variant=decide if j==0 else ('wait' if j==2 else {'move':'direct','direct':'move'}[json.loads(path.read_bytes())['branch']])
            r=rr.run(seed,4,delay,3,'recenter',variant,0)
            assert not any(r['warnings']) and 'abort' not in r
            if j:
                primary=json.loads((D/'runs'/f'{name}-0.json').read_bytes())
                assert [e['qpos_sha256'] for e in primary['events'][1:5]]==[e['qpos_sha256'] for e in r['events'][1:5]]
            dest.with_suffix('.part').write_text(json.dumps(r)+'\n')
            dest.with_suffix('.part').replace(dest)
            print(name,j,r['branch'],r['events'][-2]['predicate'],r['events'][-1]['predicate'],flush=True)
            gc.collect()
