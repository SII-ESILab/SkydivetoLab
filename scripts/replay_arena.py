from pathlib import Path
import sys, json, hashlib, gc
import mujoco as mj
import lift_height, replay_scenes as scene
D=Path(sys.argv[1]).resolve()
assert mj.__version__=='3.3.0'
compile_spec=mj.MjSpec.compile

def run(seed, key, mib, path):
    stats=dict(key=key,mib=mib,peak_contacts=0,peak_constraints=0,peak_arena=0,warnings=[0]*8)
    def compile(self):
        if mib:self.memory=mib*1024**2
        return compile_spec(self)
    mj.MjSpec.compile=compile
    class Tracker(Meter):
        def step(self,info):
            super().step(info)
            x=self.expert
            data=x.data
            stats['arena']=int(x.model.narena)
            stats['peak_arena']=int(data.maxuse_arena)
            stats['peak_contacts']=int(data.maxuse_con)
            stats['peak_constraints']=int(data.maxuse_efc)
            stats['warnings']=data.warning.number.tolist()
            if self.steps==2335:
                stats['pre']=hashlib.sha256(data.qpos.tobytes()+data.qvel.tobytes()).hexdigest()
    lift_height.Meter=Tracker
    row=scene.run(seed,path)
    assert not mib or stats['arena']==mib*1024**2
    row.update(stats)
    return row

Meter=lift_height.Meter
groups,_,_=scene.catalog()
cases=[(s,k) for s in (1602,1601,1603) for k in (0,6,2,7)]
schedule=[(1602,k,0) for k in (0,6)]+[(s,k,64) for s,k in cases]+[(s,k,128) for s,k in cases[::-1]]
for seed,key,mib in schedule:
    if (D/'STOP').exists():break
    f=D/'runs'/f'{seed}-{key}-{mib}.json'
    if f.exists():continue
    row=run(seed,key,mib,groups[key])
    f.with_suffix('.tmp').write_text(json.dumps(row)+'\n')
    f.with_suffix('.tmp').rename(f)
    print(seed,key,mib,row.get('abort','ok'),row['events'][-1]['predicate'],row.get('after',{}).get('predicate'),row['arena'],row['peak_arena'],row['warnings'],flush=True)
    gc.collect()
