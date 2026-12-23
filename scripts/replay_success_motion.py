"""Measure motion on all historically successful transfer sequences."""
import json, sys, gc, os
from pathlib import Path
from replay_scenes import catalog
from replay_motion import Profile,ROOT

def cases():
    paths,cells,_=catalog()
    selected={}
    for r in cells:
        if r['mode']==r['origin'] and r['original']:
            selected.setdefault((r['seed'],r['key']),[]).append(r['cell'])
    return paths,selected

def simulate(seed,key,path,frames=None):
    lab=Profile(ROOT/'.local/autobio/autobio',seed)
    try:
        lab.steps=lab.reversals=0
        lab.peak=0.
        lab.z=[]
        x=lab.expert
        ev=[lab.checkpoint('reset')]
        for skill in path:
            if skill=='withdraw':lab.track=False
            if frames and skill=='release_tube':
                from PIL import Image
                old=x.step_and_log
                start=lab.steps
                def snap():
                    j=lab.steps-start
                    if j in [0,25,50,60,65,70,75,80,90,100,150,200]:
                        Image.fromarray(lab.render()).save(frames/f'{key}-{j}.png')
                def step(info):
                    old(info)
                    snap()
                snap()
                x.step_and_log=step
            lab.action(skill)
            if frames and skill=='release_tube':x.step_and_log=old
            if skill=='transfer_tube':
                lab.capture()
                lab.track=True
            ev.append(lab.checkpoint(skill))
        x.wait(500)
        ev.append(lab.checkpoint('hold'))
        return dict(seed=seed,key=key,source_sha256=lab.source_hash,step_s=float(x.dt),
                    events=ev,z_mm=lab.z,mujoco=lab.mj.__version__)
    finally:
        lab.close()
        os.chdir(ROOT)

if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=True,parents=True)
    frames=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None
    if frames:frames.mkdir(exist_ok=True,parents=True)
    paths,selected=cases()
    ref=json.loads((ROOT/'dist/research/transfer-scenes-20261220.json').read_text())['records']
    for seed,key in sorted(selected):
        if (out.parent/'STOP').exists():break
        f=out/f'{seed}-{key:02d}.json'
        if frames and (seed!=212 or key not in (2,7)):continue
        if not frames and f.exists():continue
        r=simulate(seed,key,paths[key],frames)
        old,=[s for s in ref if s['seed']==seed and s['key']==key]
        assert r['events']==old['events']+[old['after']]
        if frames:assert r==json.loads(f.read_text())
        else:
            f.with_suffix('.part').write_text(json.dumps(r)+'\n')
            f.with_suffix('.part').replace(f)
        print(seed,key,selected[seed,key],len(r['z_mm']),flush=True)
        gc.collect()
