"""Interrupt a horizontal transfer at a fixed step, then replan the correct suffix."""
import gc, hashlib, json, os, sys
from pathlib import Path
import mujoco as mj
from lift_height import Meter, ROOT, BASE

class Cut(Exception):
    pass

class Track(Meter):
    watching=False
    def step(self,info):
        super().step(info)
        if not self.watching:
            return
        x=self.expert
        ids=x.model.geom_bodyid
        if any(set(ids[pair]) == self.pair for pair in x.data.contact.geom):
            self.contacts.append(self.steps-self.start)
        if self.steps-self.start==self.limit:
            raise Cut()

def trial(seed,kind,steps,frames):
    lab=Track(ROOT/'.local/autobio/autobio',seed)
    try:
        x=lab.expert
        lab.steps=lab.reversals=0
        lab.peak=0.
        lab.contacts=[]
        lab.pair={x.object.body_id,x.model.body('1/centrifuge_10slot').id}
        assert x.dt==.002 and int(x.model.narena)==64*1024**2
        row=dict(seed=seed,kind=kind,delay=steps,source_sha256=lab.source_hash,events=[])
        def snap(skill):
            rec=lab.checkpoint(skill)
            if frames and seed==1602 and skill in ('prefix','lift_tube','transfer_tube','submit'):
                img=lab.png()
                (frames/f'{kind}-{steps}-{skill}.png').write_bytes(img)
                rec['frame']=hashlib.sha256(img).hexdigest()
            row['events'].append(rec)
        snap('reset')
        for skill in BASE[:2]:
            lab.action(skill)
            snap(skill)
        lab.start=lab.steps
        lab.limit=steps
        if steps:
            lab.watching=True
            try:
                if kind=='move':lab.action('transfer_tube')
                else:x.wait(steps)
            except Cut:pass
            finally:lab.watching=False
        assert lab.steps==lab.start+steps
        row.update(source_contact_steps=len(lab.contacts),first_contact=next(iter(lab.contacts),None))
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
        row['warnings']=x.data.warning.number.tolist()
        return row
    finally:
        lab.close()
        os.chdir(ROOT)

def cases():
    for delay in (0,100,200,50,150,300):
        for seed in (1602,1601,1603,1604,1605,1606,1607,1608):
            arms=['move','wait'] if delay else ['direct']
            for kind in (arms if seed%2==0 else arms[::-1]):
                yield seed,kind,delay

if __name__=='__main__':
    d=Path(sys.argv[1]).resolve()
    worker, n = map(int, sys.argv[2:4])
    assert mj.__version__=='3.3.0'
    original=mj.MjSpec.compile
    def compile_arena(self):
        self.memory=64*1024**2
        return original(self)
    mj.MjSpec.compile=compile_arena
    for i,(seed,kind,steps) in enumerate(cases()):
        if (d/'STOP').exists():break
        f=d/'runs'/f'{seed}-{kind}-{steps}.json'
        if f.exists() or i%n!=worker:continue
        row=trial(seed,kind,steps,d/'frames')
        f.with_suffix('.part').write_text(json.dumps(row)+'\n')
        f.with_suffix('.part').replace(f)
        print(seed,kind,steps,row.get('abort','ok'),row['source_contact_steps'],row['events'][-2]['predicate'],row['events'][-1]['predicate'],flush=True)
        gc.collect()
