from pathlib import Path
import sys,json,hashlib,gc
import numpy as np
import mujoco as mj
import replay_recenter as rr

assert mj.__version__=='3.3.0'
orig=mj.MjSpec.compile
def compile_arena(self):
    self.memory=64*1024**2
    return orig(self)
mj.MjSpec.compile=compile_arena
D=Path(sys.argv[1]).resolve()
pair={'left':3,'right':1}[sys.argv[2]]
(D/'runs').mkdir(parents=True,exist_ok=True)
class Center(rr.Track):
    def action(self,name):
        if name=='lower_tube' and variant!='direct':
            from kinematics import Pose
            x=self.expert
            d=x.data
            cur=x.arm.get_site_pose(d)
            error=x.tube_end_pos[:2]-x.object.get_body_pose(d).pos[:2]
            size=np.linalg.norm(error)
            assert size>.006
            delta=error*min(1,.030/size)
            pos=cur.pos.copy()
            pos[:2]+=delta
            plan=x.planner.jnt_traj(x.interpolate(cur,Pose(pos,cur.quat),10))
            steps=int((plan.duration+.2)/x.dt)
            for j in range(steps):
                if variant=='align' and j%x.period==0:
                    d.ctrl[x.arm.act_span]=x.planner.query(plan,j*x.dt)
                x.step_and_log({})
            info.update(dx=float(delta[0]*1000),dy=float(delta[1]*1000),added=steps,after=self.checkpoint(variant))
        return super().action(name)
rr.Track=Center
for k in [0,1]:
    for seed in range(2601,2617):
        delay=(200,225)[(seed+k)%2]
        tags=['direct']+(['align','pause'] if (seed//2+k)%2 else ['pause','align'])
        for variant in tags:
            if (D/'STOP').exists():sys.exit()
            f=D/'runs'/f'{seed}-{delay}-{variant}.json'
            if f.exists():
                r=json.loads(f.read_bytes())
            else:
                info={'added':0}
                r=rr.run(seed,4,delay,pair,'recenter','direct',0)
                assert 'abort' not in r and not any(r['warnings'])
                r['intervention']=variant
                r['correction']=info
                if variant!='direct':
                    assert r['events'][:7]==prefix
                    assert info['after']['steps']==prefix[-1]['steps']+info['added']
                f.with_suffix('.part').write_text(json.dumps(r)+'\n')
                f.with_suffix('.part').replace(f)
                print(seed,delay,variant,r['events'][6]['body_xy'],info['added'],r['events'][-2]['predicate'],r['events'][-1]['predicate'],flush=True)
                gc.collect()
            if variant=='direct':
                prefix=r['events'][:7]
                assert prefix[-1]['skill']=='transfer_tube'
                if prefix[-1]['body_xy']<=6:break
