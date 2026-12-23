from pathlib import Path
import json
from replay_decoder_transfer import jobs,events

SEEDS=range(1601,1609)

def catalog():
    groups={}
    cells=[]
    refs={}
    for tag,r,_,old in jobs():
        if r['task']!='transfer':continue
        for mode in ['point','label']:
            rec=old[mode]
            path=tuple(s for t,s in events(rec))
            assert rec['submitted']==bool(path and path[-1]=='submit')
            key=None
            if rec['submitted']:
                key=groups.setdefault(path,len(groups))
                refs.setdefault((r['seed'],key),[]).append(rec)
            cells.append(dict(cell=r['cell'],origin=r['method'],seed=r['seed'],model=r['model'],
                              mode=mode,key=key,original=rec['success']))
    assert len(cells)==48 and len(groups)==14
    return list(groups),cells,refs

def run(seed,path):
    from lift_height import Meter, ROOT
    import os
    lab=Meter(ROOT/'.local/autobio/autobio',seed)
    try:
        x=lab.expert
        lab.peak=0.
        lab.steps=lab.reversals=0
        stages=[lab.checkpoint('reset')]
        row=dict(seed=seed,source_sha256=lab.source_hash,step_s=float(x.dt),
                 source=(1000*x.object.get_body_pose(x.data).pos[:2]).round(6).tolist(),
                 target=(1000*x.tube_end_pos[:2]).round(6).tolist(),events=stages)
        assert not stages[0]['predicate'] and row['step_s']==.002
        for skill in path:
            error=None
            try:lab.action(skill)
            except (ValueError,TypeError,AttributeError) as e:error=type(e).__name__
            except lab.mj.FatalError as e:
                if 'mj_stackAlloc' not in str(e):raise
                row.update(abort=skill,reason='constraint_stack',steps=lab.steps,peak_mm=round(lab.peak,6),resets=lab.reversals)
                return row
            except AssertionError as e:
                if not str(e).startswith('Near unreachable:'):raise
                row.update(abort=skill,reason='ik_unreachable')
                return row
            ev=lab.checkpoint(skill)
            ev['error']=error
            stages.append(ev)
        assert stages[-1]['submitted']
        try:x.wait(500)
        except lab.mj.FatalError as e:
            if 'mj_stackAlloc' not in str(e):raise
            row.update(abort='hold',reason='constraint_stack')
            return row
        row['after']=lab.checkpoint('hold')
        assert row['after']['steps']==stages[-1]['steps']+500
        return row
    finally:
        lab.close()
        os.chdir(ROOT)

def check_original(v,refs):
    assert len(refs)
    for rec in refs:
        assert len(v['events'])==1+len(rec['events'])
        for a,b in zip(v['events'][1:],rec['events']):
            assert all(a[k]==b[k] for k in ('sim_s','skill','error')) and a['predicate']==b['passed'],(a,b)

def order():
    groups,cells,refs=catalog()
    yield from sorted(refs)
    for seed in SEEDS:
        for k in range(len(groups)):yield seed,(k+seed-SEEDS.start)%len(groups)

if __name__=='__main__':
    import sys,gc
    groups,cells,refs=catalog()
    print('calibration',len(refs),'total',len(list(order())),flush=True)
    if len(sys.argv)==1:sys.exit()
    folder=Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True,parents=True)
    workers,part=map(int,sys.argv[2:4])
    for i,(seed,key) in enumerate(order()):
        if (folder.parent/'STOP').exists():break
        f=folder/f'{seed}-{key:02d}.json'
        if i%workers!=part or f.exists():continue
        v=run(seed,groups[key])
        if (seed,key) in refs:check_original(v,refs[seed,key])
        f.with_suffix('.part').write_text(json.dumps(v)+'\n')
        f.with_suffix('.part').replace(f)
        print(seed,key,v.get('abort','ok'),v['events'][-1]['predicate'],v.get('after',{}).get('predicate'),flush=True)
        gc.collect()
