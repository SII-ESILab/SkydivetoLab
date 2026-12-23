"""Audit submission before release with a matched delay and a physical withdrawal probe."""
from pathlib import Path
import gc, json, os, sys
import numpy as np
from PIL import Image
from lift_height import Meter, ROOT, BASE
from audit_release_contact import measure

def trial(seed,arm,folder):
    lab=Meter(ROOT/'.local/autobio/autobio',seed)
    try:
        from kinematics import Pose
        lab.steps=lab.reversals=0
        lab.peak=0.
        x=lab.expert
        assert x.dt==.002 and lab.source_hash=='cb29295dda8f3190008e4d595c4d7fe4cc7a115ca64ecf025f31e3183721a163'
        log=[]
        def record(skill):
            event=lab.checkpoint(skill)
            event.update(measure(lab))
            log.append(event)
            if seed<=1702 and skill in ('submit','probe'):
                Image.fromarray(lab.render()).save(folder/'frames'/f'{seed}-{arm}-{skill}.png')
        for action in BASE[:5]:
            lab.action(action)
            record(action)
        if arm=='release':
            lab.action('release_tube')
            record('release_tube')
        elif arm=='wait':
            x.wait(200)
            record('wait')
        lab.action('submit')
        record('submit')
        assert lab.steps-log[4]['steps']==(0 if arm=='early' else 200)
        x.wait(500)
        record('hold')
        cur=x.arm.get_site_pose(x.data)
        x.path_follow(x.interpolate(cur,Pose(cur.pos+np.array([0,0,.1]),cur.quat),20))
        record('probe')
        return dict(seed=seed,arm=arm,events=log,source_sha256=lab.source_hash,mujoco=lab.mj.__version__)
    finally:
        lab.close()
        os.chdir(ROOT)

if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    for name in ('frames','runs'):(out/name).mkdir(exist_ok=True,parents=True)
    arms=['early','wait','release']
    for seed in range(1701,1713):
        for arm in arms:
            if (out/'STOP').exists():sys.exit()
            f=out/'runs'/f'{seed}-{arm}.json'
            if f.exists():continue
            print('start',seed,arm,flush=True)
            rec=trial(seed,arm,out)
            f.with_suffix('.tmp').write_text(json.dumps(rec)+'\n')
            f.with_suffix('.tmp').replace(f)
            s,h,x=rec['events'][-3:]
            print('end',seed,arm,s['predicate'],s['pads'],round(x['height']-h['height'],3),flush=True)
            gc.collect()
        arms=arms[1:]+arms[:1]
