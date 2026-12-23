"""Record rack contact steps with the same pre-transfer time within each seed."""
import json
import math
import sys
from pathlib import Path
import lift_height as lift
from verify_lift_height import SOURCE, check

COARSE=['50','55','60','65','70','75']
FINE=['55','56','57','58','59','60']


def spans(steps):
    """Inclusive pairs of first and last observed step, counting from one."""
    intervals=[]
    for k in steps:
        if not intervals or intervals[-1][1]+1!=k:
            intervals.append([k,k])
        else:
            intervals[-1][1]=k
    return intervals


class Probe(lift.Meter):
    def checkpoint(self,skill):
        if skill=='intervention':
            self.before=super().checkpoint(skill)
            self.pause=self.reference_steps-self.steps if self.reference_steps is not None else 0
            assert self.pause>=0
            self.expert.wait(self.pause)
            self.start=self.steps
            self.obs={'source':[], 'target':[], 'gap':[]}
            x=self.expert
            self.racks={x.model.body(f'{i}/centrifuge_10slot').id:k for i,k in [(1,'source'),(2,'target')]}
        ev=super().checkpoint(skill)
        if skill=='transfer_tube':
            self.start=None
            self.profile.update(pause=self.pause,before=self.before,contacts={
                k:[len(seq),seq[0],seq[-1]] if seq else [0,None,None] for k,seq in self.obs.items()})
            if self.detail:
                self.profile['intervals']={k:spans(v) for k,v in self.obs.items()}
        return ev

    def step(self,info):
        super().step(info)
        if getattr(self,'start',None) is None:return
        x=self.expert
        delta=self.steps-self.start
        ids=x.model.geom_bodyid
        touch=set()
        for pair in x.data.contact.geom:
            a,b=ids[pair]
            if a==x.object.body_id:touch.add(b)
            if b==x.object.body_id:touch.add(a)
        for k in touch.intersection(self.racks):self.obs[self.racks[k]].append(delta)
        if math.dist(x.data.qpos[x.object.cap_pos_span],x.object.get_body_pose(x.data).pos)>.015:
            self.obs['gap'].append(delta)


def run(seed,mode,reference,detail):
    class Scene(Probe):
        reference_steps=reference
        profile={}
    Scene.detail=detail
    saved=lift.Meter
    try:
        lift.Meter=Scene
        row=lift.trial(seed,mode,None)
    finally:
        lift.Meter=saved
    row.update(Scene.profile)
    return row


def collect(folder,seeds):
    data=check(json.loads(SOURCE.read_text()))
    for seed in seeds:
        fine=seed in range(1501,1509)
        assert fine or seed in range(1401,1413)
        modes=FINE if fine else COARSE
        offset=(seed-(1501 if fine else 1401))%6
        ref=None if fine else data[seed,'75']['events']
        order=(['75'] if fine else [])+modes[offset:]+modes[:offset]
        for m in order:
            if (folder/'STOP').exists():return
            f=folder/('fine' if fine else 'runs')/f'{seed}-{m}.json'
            f.parent.mkdir(parents=True,exist_ok=True)
            if f.exists():
                r=json.loads(f.read_text())
            else:
                r=run(seed,m,ref[3]['steps'] if ref else None,fine)
                f.with_suffix('.tmp').write_text(json.dumps(r)+'\n')
                f.with_suffix('.tmp').replace(f)
                ev=r['events'][-1]
                print(seed,m,r.get('pause'),r.get('contacts'),ev['predicate'],round(ev['peak_mm'],1),flush=True)
            if ref is None:ref=r['events']
            assert r['events'][:3]==ref[:3] and r['events'][3]['steps']==ref[3]['steps']
            if not fine and m=='75':
                assert all(r[k]==v for k,v in data[seed,m].items())
            if not fine and m=='50':assert r['before']==data[seed,m]['events'][3]


if __name__=='__main__':
    seeds=list(map(int,sys.argv[2:])) or [*range(1401,1413),*range(1501,1509)]
    collect(Path(sys.argv[1]).resolve(),seeds)
