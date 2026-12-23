"""Compare equal holds before and after the horizontal transfer."""
from pathlib import Path
import json,sys,math
import rack_clearance as rc
d=Path(sys.argv[1]).resolve()
(d/'runs').mkdir(parents=True,exist_ok=True)
rows=json.loads(Path('dist/research/rack-clearance-20261220.json').read_text())['fine']['runs']
refs={(r['seed'],r['mode']):r for r in rows}
class Record(rc.Probe):
    def checkpoint(self,skill):
        ev=super().checkpoint(skill)
        if skill=='transfer_tube':
            if post:self.expert.wait(post)
            self.profile['descent']=rc.lift.Meter.checkpoint(self,'descent_start')
            self.descending=True
            self.first_hit=None
            self.contact_steps=[]
        elif skill=='lower_tube':
            self.descending=False
            self.profile.update(first_hit=self.first_hit,lower_contacts=rc.spans(self.contact_steps))
        return ev
    def step(self,info):
        super().step(info)
        if not getattr(self,'descending',False):return
        x=self.expert
        ids=x.model.geom_bodyid
        for pair in x.data.contact.geom:
            a,b=ids[pair]
            if (a==x.object.body_id and self.racks.get(b)=='target') or (b==x.object.body_id and self.racks.get(a)=='target'):
                self.contact_steps.append(self.steps-self.profile['descent']['steps'])
                if self.first_hit is None:
                    body=x.object.get_body_pose(x.data).pos*1000
                    horiz=1000*math.dist(body[:2]/1000,x.tube_end_pos[:2])
                    self.first_hit=dict(step=self.contact_steps[-1],height=round(float(body[2]),6),body_xy=round(horiz,6))
                break
rc.Probe=Record
for seed in (map(int,sys.argv[2:]) if sys.argv[2:] else range(1501,1509)):
    for mode in (['58','57','59'] if seed==1507 else ['58']):
        ref=refs[seed,mode]
        base=ref['events'][3]['steps']
        arms=[(100,0),(0,100),(250,0),(0,250)]
        i=(seed+int(mode))%4
        for pre,post in [(0,0)]+arms[i:]+arms[:i]:
            if (d/'STOP').exists():sys.exit()
            dest=d/'runs'/f'{seed}-{mode}-{pre}-{post}.json'
            if dest.exists():continue
            r=rc.run(seed,mode,base+pre,True)
            assert r['before']==ref['before']
            assert r['events'][:3]==ref['events'][:3]
            if not pre:assert r['events'][:5]==ref['events'][:5]
            if not pre and not post:assert {k:r[k] for k in ref}==ref
            assert r['descent']['steps']-r['events'][4]['steps']==post
            assert r['events'][3]['steps']==base+pre
            r.update(pre=pre,post=post)
            dest.with_suffix('.part').write_text(json.dumps(r)+'\n')
            dest.with_suffix('.part').replace(dest)
            e=r['events'][-1]
            print(seed,mode,pre,post,r['descent']['body_xy'],r['first_hit'],e['height'],e['predicate'],e['peak_mm'],e['resets'],flush=True)
