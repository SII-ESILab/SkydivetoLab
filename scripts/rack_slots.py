"""Move the two rack slots independently while preserving each arm initialization."""
import os, json, math, sys, hashlib
from pathlib import Path
import numpy as np
from controller_triplets import ROOT, ARMS, TransferLab, measure
from audit_release_contact import measure as contact

CELLS=((-128,236),(-164,200),(-128,200),(-164,236))
XPAIRS=((282,282),(318,318),(282,318),(318,282))
def locate(rack, data, xy):
    for row in range(2):
        for col in range(5):
            p=rack.get_position(data,row,col,'50ml')
            if np.allclose(1000*p[:2],xy,rtol=0,atol=1e-6):
                return p,row,col
    raise ValueError('Missing requested rack coordinate')

class Trial(TransferLab):
    def step(self,info):
        x=self.expert
        before=x.data.time
        super().step(info)
        self.reversed |= bool(x.data.time<before)
        self.maxsep=max(self.maxsep,math.dist(x.data.qpos[x.object.cap_pos_span],x.object.get_body_pose(x.data).pos)*1000)

def run(seed,cell):
    lab=Trial(ROOT/'.local/autobio/autobio',seed)
    try:
        lab.maxsep=0.
        lab.reversed=False
        x=lab.expert
        d=x.data
        sx,tx=XPAIRS[(seed-1301)%4]
        sy,ty=CELLS[cell]
        src,sr,sc=locate(x.rack1,d,(sx,sy))
        dst,tr,tc=locate(x.rack2,d,(tx,ty))
        assert d.time==0
        d.qpos[x.object.body_pos_span]=src
        d.qpos[x.object.cap_pos_span]=src
        lab.mj.mj_kinematics(x.model,d)
        x.tube_end_pos=dst
        x.task_info['prefix']=f'pick up the centrifuge tube and move it to the other rack, row {tr}, col {tc}'
        arm=np.concatenate([d.qpos[x.arm.jnt_span],d.ctrl[x.arm.act_span]])
        events=[]
        for skill in ['reset',*ARMS['omit']]:
            error=None
            if skill!='reset':
                try: lab.action(skill)
                except (AttributeError,TypeError,ValueError) as exc: error=type(exc).__name__
            ev=measure(lab,skill,error)
            ev['pads']=sum('pad' in s for s in contact(lab)['cap_contacts'])
            ev['pinch_xy']=round(math.dist(x.arm.get_site_pose(d).pos[:2],dst[:2])*1000,6)
            events.append(ev)
        return dict(seed=seed,cell=cell,source=[sx,sy],target=[tx,ty],slots=[sr,sc,tr,tc],
                    arm_sha256=hashlib.sha256(arm.astype('<f8').tobytes()).hexdigest(),
                    source_sha256=lab.source_hash,mujoco=lab.mj.__version__,events=events,
                    reversed=lab.reversed,maxsep=round(lab.maxsep,6))
    finally:
        lab.close()
        os.chdir(ROOT)

if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    for seed in range(1301,1309):
        for k in range(4):
            cell=(seed-1301+k)%4
            if (out.parent/'STOP').exists():sys.exit()
            p=out/f'{seed}-{cell}.json'
            if p.exists():continue
            row=run(seed,cell)
            p.with_suffix('.part').write_text(json.dumps(row)+'\n')
            p.with_suffix('.part').replace(p)
            e=row['events'][3]
            print(seed,cell,e['pads'],e['cap_xy'],e['pinch_xy'],row['maxsep'],row['reversed'],flush=True)
