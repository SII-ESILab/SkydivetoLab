"""Matched motion samples in the simulation after horizontal travel."""
from pathlib import Path
import sys,os,json,gc
from lift_height import Meter,ROOT
from replay_scenes import catalog,SEEDS

class Profile(Meter):
    track=False
    def step(self,info):
        super().step(info)
        if self.track:self.capture()
    def capture(self):
        x=self.expert
        self.z.append(round(float(1000*x.object.get_body_pose(x.data).pos[2]),8))

def trial(seed,arm,reference,path):
    dt=reference['step_s']
    lower=reference['events'][5]['steps']-reference['events'][4]['steps']
    assert dt==.002 and lower>0 and reference['events'][5]['skill']=='lower_tube'
    lab=Profile(ROOT/'.local/autobio/autobio',seed)
    try:
        x=lab.expert
        assert lab.source_hash==reference['source_sha256'] and float(x.dt)==dt
        lab.steps=lab.reversals=0
        lab.peak=0.
        events=[lab.checkpoint('reset')]
        for skill in path:
            if skill=='lower_tube':
                lab.z=[]
                lab.capture()
                lab.track=True
                if arm=='skip':continue
                if arm=='wait':
                    x.wait(lower)
                    events.append(lab.checkpoint('wait'))
                    continue
            if skill=='release_tube':at=len(lab.z)-1
            lab.action(skill)
            if skill=='release_tube':lab.track=False
            events.append(lab.checkpoint(skill))
        assert at==(0 if arm=='skip' else lower)
        assert len(lab.z)==events[-3]['steps']-events[4]['steps']+1
        x.wait(500)
        events.append(lab.checkpoint('hold'))
        return dict(seed=seed,arm=arm,events=events,step_s=dt,release_index=at,
                    z_mm=lab.z,source_sha256=lab.source_hash,mujoco=lab.mj.__version__)
    finally:
        lab.close()
        os.chdir(ROOT)

if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    records=json.loads((ROOT/'dist/research/transfer-scenes-20261220.json').read_text())['records']
    out.mkdir(parents=True,exist_ok=True)
    groups,_,_=catalog()
    assert groups[2][:4]+groups[2][5:]==groups[7]
    arms=['lower','wait','skip']
    for i,seed in enumerate(SEEDS):
        if i%int(sys.argv[2])!=int(sys.argv[3]):continue
        def ref(k):return next(r for r in records if (r["seed"],r["key"])==(seed,k))
        for arm in arms[i%3:]+arms[:i%3]:
            if (out.parent/'STOP').exists():sys.exit()
            f=out/f'{seed}-{arm}.json'
            if f.exists():continue
            row=trial(seed,arm,ref(2),groups[2])
            base=ref(7 if arm=='skip' else 2)
            n=5 if arm=='wait' else len(row['events'])
            assert row['events'][:n]==(base['events']+[base['after']])[:n]
            f.with_suffix('.part').write_text(json.dumps(row)+'\n')
            f.with_suffix('.part').replace(f)
            print(seed,arm,row['events'][-2]['predicate'],row['events'][-1]['predicate'],flush=True)
            gc.collect()
