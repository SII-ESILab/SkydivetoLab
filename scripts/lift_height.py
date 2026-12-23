"""Matched rack transfer experiments. The unedited lift sets the wait duration."""
import json
import math
import os
import sys
from pathlib import Path
import numpy as np
from controller_triplets import BASE, ROOT, TransferLab, measure
from audit_release_contact import measure as contacts


class Meter(TransferLab):
    def step(self,info):
        x=self.expert
        before=x.data.time
        super().step(info)
        self.steps+=1
        self.reversals+=int(x.data.time<before)
        sep=math.dist(x.data.qpos[x.object.cap_pos_span],x.object.get_body_pose(x.data).pos)
        self.peak=max(self.peak,1000*sep)

    def checkpoint(self,skill):
        x=self.expert
        ev=measure(self,skill,None)
        tcp=x.arm.get_site_pose(x.data).pos
        ev.update(steps=self.steps, peak_mm=round(self.peak,6), resets=self.reversals,
                  pads=sum('pad' in s for s in contacts(self)['cap_contacts']),
                  tool_z=round(float(tcp[2])*1000,6),
                  tool_xy=round(math.dist(tcp[:2],x.tube_end_pos[:2])*1000,6))
        return ev


def trial(seed,mode,wait):
    lab=Meter(ROOT/'.local/autobio/autobio',seed)
    try:
        from kinematics import Pose
        lab.steps=lab.reversals=0
        lab.peak=0.
        x=lab.expert
        def xy(pos):return (np.array(pos[:2])*1000).round(6).tolist()
        events=[lab.checkpoint('reset')]
        row=dict(seed=seed,mode=mode,events=events,source=xy(x.object.get_body_pose(x.data).pos),
                 target=xy(x.tube_end_pos),mujoco=lab.mj.__version__,source_sha256=lab.source_hash,
                 step_s=float(x.dt))
        for action in BASE:
            try:
                if action!='lift_tube' or mode=='100':
                    lab.action(action)
                elif mode=='wait':
                    x.wait(wait)
                elif mode!='0':
                    cur=x.arm.get_site_pose(x.data)
                    goal=Pose(cur.pos+np.array([0,0,int(mode)/1000]),cur.quat)
                    x.path_follow(x.interpolate(cur,goal,20))
            except AssertionError as exc:
                if not str(exc).startswith('Near unreachable:'):
                    raise
                row['abort']=action
                break
            events.append(lab.checkpoint('intervention' if action=='lift_tube' else action))
        return row
    finally:
        lab.close()
        os.chdir(ROOT)


if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    variants=['wait','0','25','50','75']
    for seed in (map(int,sys.argv[2:]) if sys.argv[2:] else range(1401,1413)):
        i=(seed-1401)%5
        wait=None
        for mode in ['100']+variants[i:]+variants[:i]:
            path=out/f'{seed}-{mode}.json'
            if (out.parent/'STOP').exists():sys.exit()
            if path.exists():
                r=json.loads(path.read_text())
            else:
                r=trial(seed,mode,wait)
                path.with_suffix('.part').write_text(json.dumps(r)+'\n')
                path.with_suffix('.part').replace(path)
                last=r['events'][-1]
                print(seed,mode,last['predicate'],last['peak_mm'],last['resets'],r.get('abort'),flush=True)
            if mode=='100':
                wait=r['events'][3]['steps']-r['events'][2]['steps']
                assert wait>0
