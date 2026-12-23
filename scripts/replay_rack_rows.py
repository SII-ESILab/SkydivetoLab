from pathlib import Path
import sys,hashlib,json,gc,os
import numpy as np
import mujoco as mj
from rack_slots import locate,XPAIRS
from replay_late_lift import Track,Cut,ROOT,BASE

def run(seed,cell,delay,pair):
    lab=Track(ROOT/'.local/autobio/autobio',seed)
    try:
        x=lab.expert
        lab.steps=lab.reversals=0
        lab.contacts=[]
        lab.peak=0.
        d=x.data
        assert d.time==0 and x.dt==.002 and int(x.model.narena)==64*1024**2
        sx,tx=XPAIRS[pair]
        sy=-[164,200,236][cell//3]
        ty=[164,200,236][cell%3]
        src,sr,sc=locate(x.rack1,d,(sx,sy))
        dst,tr,tc=locate(x.rack2,d,(tx,ty))
        d.qpos[x.object.body_pos_span]=src
        d.qpos[x.object.cap_pos_span]=src
        mj.mj_kinematics(x.model,d)
        x.tube_end_pos=dst
        x.task_info['prefix']=f'pick up the centrifuge tube and move it to the other rack, row {tr}, col {tc}'
        arm=np.concatenate([d.qpos[x.arm.jnt_span],d.ctrl[x.arm.act_span]])
        row=dict(seed=seed,cell=cell,delay=delay,source=[sx,sy],target=[tx,ty],slots=[sr,sc,tr,tc],
                 arm_sha256=hashlib.sha256(arm.astype('<f8').tobytes()).hexdigest(),
                 source_sha256=lab.source_hash,events=[lab.checkpoint('reset')])
        lab.pair={x.object.body_id,x.model.body('1/centrifuge_10slot').id}
        def snap(name):
            e=lab.checkpoint(name)
            e['qpos_sha256']=hashlib.sha256(d.qpos.tobytes()+d.qvel.tobytes()+d.ctrl.tobytes()).hexdigest()
            row['events'].append(e)
        for skill in BASE[:2]:
            lab.action(skill)
            snap(skill)
        lab.start=lab.steps
        lab.limit=delay
        if delay:
            lab.watching=True
            try:lab.action('transfer_tube')
            except Cut:pass
            finally:lab.watching=False
        assert lab.steps==lab.start+delay
        row.update(contact=len(lab.contacts))
        snap('prefix')
        for skill in BASE[2:]:
            try:lab.action(skill)
            except (ValueError,TypeError,AttributeError,AssertionError,mj.FatalError) as e:
                row.update(abort=skill,reason=type(e).__name__)
                break
            snap(skill)
        else:
            x.wait(500)
            snap('hold')
        row['warnings']=d.warning.number.tolist()
        return row
    finally:
        lab.close()
        os.chdir(ROOT)

def schedules():
    for k in range(6):
        for seed in range(1801,1809):
            cell=4*((k+seed)%2)
            pair=(seed-1801+1+k//2)%4
            for delay in ((0,150) if (seed+k//2)%2 else (150,0)):
                yield seed,cell,pair,delay
    for k in range(2):
        for seed in range(1901,1909):
            cell=4
            pair=2+(k+seed-1901)%2
            for delay in ((0,150) if ((seed-1901)//2+k)%2 else (150,0)):
                yield seed,cell,pair,delay

if __name__=='__main__':
    assert mj.__version__=='3.3.0'
    original=mj.MjSpec.compile
    def compile_arena(self):
        self.memory=64*1024**2
        return original(self)
    mj.MjSpec.compile=compile_arena
    d=Path(sys.argv[1]).resolve()
    for seed,cell,pair,delay in schedules():
        if (d/'STOP').exists():sys.exit()
        f=d/'runs'/f'{seed}-{cell}-{pair}-{delay}.json'
        if f.exists():continue
        row=run(seed,cell,delay,pair)
        f.with_suffix('.part').write_text(json.dumps(row)+'\n')
        f.with_suffix('.part').replace(f)
        print(seed,cell,pair,delay,row.get('abort','ok'),row['events'][-2]['predicate'],row['events'][-1]['predicate'],flush=True)
        gc.collect()
