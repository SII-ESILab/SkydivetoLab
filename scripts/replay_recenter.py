"""Matched control commands at interrupted transfer states."""
from pathlib import Path
import sys,hashlib,json,gc,os
import numpy as np
import mujoco as mj
from rack_slots import locate,XPAIRS
from replay_late_lift import Track,Cut,ROOT,BASE

def run(seed,cell,delay,pair,mode,variant=None,offset=None):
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
        grip=x.arm.get_site_pose(d).pos.copy()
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
        if mode=='immediate':
            diff=float(np.linalg.norm(grip[:2]-x.arm.get_site_pose(d).pos[:2])*1000)
            row.update(mode=mode,repair_steps=0,before_mm=diff,after_mm=diff)
        else:
            from kinematics import Pose
            cur=x.arm.get_site_pose(d)
            back=cur.pos.copy()
            back[:2]=grip[:2]
            path=x.interpolate(cur,Pose(back,cur.quat),5)
            plan=x.planner.jnt_traj(path)
            steps=int((plan.duration+.2)/x.dt)
            if offset is not None:
                assert mode=="recenter" and offset in (-3,0,3)
                unit=(cur.pos[:2]-grip[:2])/np.linalg.norm(cur.pos[:2]-grip[:2])
            duration=plan.duration
            if offset:
                back[:2]=grip[:2]+(offset/1000)*unit
                path=x.interpolate(cur,Pose(back,cur.quat),5)
                plan=x.planner.jnt_traj(path)
            ratio=plan.duration/duration
            if offset is not None:
                row.update(offset=offset,ratio=float(ratio),duration=float(duration))
            row.update(mode=mode,repair_steps=steps,before_mm=float(np.linalg.norm(grip[:2]-cur.pos[:2])*1000))
            for i in range(steps):
                if mode=='recenter' and i%x.period==0:
                    d.ctrl[x.arm.act_span]=x.planner.query(plan,i*x.dt*ratio)
                x.step_and_log({})
            row['after_mm']=float(np.linalg.norm(grip[:2]-x.arm.get_site_pose(d).pos[:2])*1000)
            if offset is not None:
                row['residual']=float((x.arm.get_site_pose(d).pos[:2]-grip[:2])@unit*1000)
            snap(mode)
        if callable(variant):
            variant=variant()
        if variant in ('move','wait','direct'):
            assert offset==0 and mode=='recenter'
            row['branch']=variant
            row['flag']=row['events'][-1]['separation']>=4
            row['added']=0
            if variant!='direct':
                at=x.arm.get_site_pose(d)
                goal=at.pos.copy()
                goal[:2]=grip[:2]-.003*unit
                path=x.interpolate(at,Pose(goal,at.quat),5)
                follow=x.planner.jnt_traj(path)
                steps=int((follow.duration+.2)/x.dt)
                row['added']=steps
                for i in range(steps):
                    if variant=='move' and i%x.period==0:
                        d.ctrl[x.arm.act_span]=x.planner.query(follow,i*x.dt)
                    x.step_and_log({})
                snap(variant)
        elif variant is not None:
            assert mode=="recenter" and variant in ("settle","regrip")
            row['variant']=variant
            for i,target in enumerate([0,240]):
                start=lab.steps
                if variant=='regrip':
                    x.gripper_control(target)
                else:
                    x.wait(200)
                assert lab.steps-start==200
                snap(variant+str(i))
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

if __name__=='__main__':
    assert mj.__version__=='3.3.0'
    original=mj.MjSpec.compile
    def compile_arena(self):
        self.memory=64*1024**2
        return original(self)
    mj.MjSpec.compile=compile_arena
    d=Path(sys.argv[1]).resolve()
    (d/'runs').mkdir(parents=True,exist_ok=True)
    experiment=sys.argv[2]
    if experiment=='center':
        for k in range(2):
            for seed in range(1901,1909):
                cell=4
                pair=2+(k+seed-1901)%2
                delay=150
                for mode in (('recenter','wait') if ((seed-1901)//2+k)%2 else ('wait','recenter')):
                    if (d/'STOP').exists():sys.exit()
                    f=d/'runs'/f'{seed}-{cell}-{pair}-{mode}.json'
                    if f.exists():continue
                    row=run(seed,cell,delay,pair,mode)
                    f.with_suffix('.part').write_text(json.dumps(row)+'\n')
                    f.with_suffix('.part').replace(f)
                    print(seed,cell,pair,mode,row.get('abort','ok'),row['events'][-2]['predicate'],row['events'][-1]['predicate'],flush=True)
                    gc.collect()
    elif experiment=='shift':
        for k in range(2):
            for seed in range(2001,2009):
                cell=[2,6][(seed-2001+k)%2]
                pair=3
                delay=150
                modes=['immediate','wait','recenter']
                shift=(seed-2001+k)%3
                for mode in modes[shift:]+modes[:shift]:
                    if (d/'STOP').exists():sys.exit()
                    f=d/'runs'/f'{seed}-{cell}-{pair}-{mode}.json'
                    if f.exists():continue
                    row=run(seed,cell,delay,pair,mode)
                    f.with_suffix('.part').write_text(json.dumps(row)+'\n')
                    f.with_suffix('.part').replace(f)
                    print(seed,cell,pair,mode,row.get('abort','ok'),row['events'][-2]['predicate'],row['events'][-1]['predicate'],flush=True)
                    gc.collect()
    else:
        raise SystemExit('Select center or shift')
