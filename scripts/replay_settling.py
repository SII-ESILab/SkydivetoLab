"""Locate the first passing step after the one failed submission, with no more actions."""
import json,sys
from pathlib import Path
from replay_motion import Profile,ROOT
from controller_triplets import measure

class Recovery(Profile):
    watch=False
    def step(self,info):
        super().step(info)
        if self.watch:
            v=measure(self,'watch',None)
            self.samples.append([v['body_xy'],v['height'],v['predicate']])

def replay(reference):
    lab=Recovery(ROOT/'.local/autobio/autobio',reference['seed'])
    try:
        lab.steps=lab.reversals=0
        lab.peak=0.
        x=lab.expert
        steps=reference['release_index']
        for ev in reference['events']:
            name=ev['skill']
            if name=='wait':x.wait(steps)
            elif name=='hold':
                lab.watch=True
                lab.samples=[]
                x.wait(500)
            elif name!='reset':lab.action(name)
            assert lab.checkpoint(name)==ev
        return lab.samples
    finally:lab.close()

if __name__=='__main__':
    source,out=map(lambda s:Path(s).resolve(),sys.argv[1:])
    r,=[v for v in json.loads(source.read_text()) if not v['events'][-2]['predicate']]
    samples=replay(r)
    out.write_text(json.dumps(samples,separators=(',',':'))+'\n')
    print('Entry transitions in milliseconds',[(i*2,v[-1]) for i,v in enumerate(samples,1) if v[-1]!=(samples[i-2][-1] if i>1 else False)])
