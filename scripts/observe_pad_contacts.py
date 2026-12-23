from pathlib import Path
import json,sys,numpy as np
import controller_triplets as m
from audit_release_contact import measure
D=Path(sys.argv[1]).resolve()
(D/'runs').mkdir(exist_ok=True,parents=True)
study=json.loads((m.ROOT/'dist/research/triplets-20261220.json').read_text())
records={(r['seed'],r['arm']):r for r in study['runs']}
class Watch(m.TransferLab):
    def action(self,name):
        self.skill=name
        result=super().action(name)
        self.capture('end')
        return result
    def step(self,info):
        super().step(info)
        if hasattr(self,'skill'):self.capture('step')
    def capture(self,stage):
        x=self.expert
        v=measure(self)
        v['phase']=self.skill
        v['stage']=stage
        v['pads']=sum('pad' in s for s in v['cap_contacts'])
        for k,p in [('target',x.tube_end_pos),('tcp',x.arm.get_site_pose(x.data).pos),('cap',x.data.qpos[x.object.cap_pos_span]),('body',x.object.get_body_pose(x.data).pos)]:
            v[k]=(p*1000).round(5).tolist()
        if stage=='end' or not rows or any(rows[-1][k]!=v[k] for k in ['phase','pads','cap_contacts']) or v['sim_s']-rows[-1]['sim_s']>=0.0499:
            rows.append(v)
m.TransferLab=Watch
for seed in [1201,1209,1213,1219,1207,1223]+[i for i in m.SEEDS if i not in {1201,1209,1213,1219,1207,1223,1210}]:
 for arm in ['omit','lift']:
    if (D/'STOP').exists():sys.exit()
    f=D/'runs'/f'{seed}-{arm}.json'
    if f.exists():continue
    rows=[]
    a=m.run(seed,arm)
    original=records[seed,arm]
    assert original==a,(seed,arm)
    tmp=f.with_suffix('.part')
    tmp.write_text(json.dumps(dict(seed=seed,arm=arm,matched=True,samples=rows))+'\n')
    tmp.replace(f)
    print(seed,arm,len(rows),[(v['phase'],v['pads']) for v in rows if v['stage']=='end'],flush=True)
