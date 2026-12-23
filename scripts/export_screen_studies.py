"""Extract auditable trial data without credentials, provider messages or user paths."""
from pathlib import Path
import sys,json,hashlib,collections
D=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2])
OUT.mkdir(exist_ok=True,parents=True)
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
def scan(kind):
    base=D/kind
    is_robot=kind!='paired'
    plan=read(base/('plan.json' if is_robot else 'matrix.json'))
    jobs=plan['jobs' if is_robot else 'runs']
    data=[]
    for i,j in enumerate(jobs):
        d=base/f'{i:02d}'
        row=dict(cell=i,**j,status='pending')
        data.append(row)
        if not d.exists():continue
        f=d/'attempt.json' if is_robot else next(d.glob('*/attempt.json'),None)
        if not f or not f.exists():continue
        a=read(f)
        p=f.parent
        if (p/'interruption.json').exists():a.update(read(p/'interruption.json'))
        if a['status'] in ['starting','running']:continue
        if is_robot:
            assert all(a[k]==v for k,v in j.items())
        else:
            assert a['task_id']==j['task'] and a['model_requested']==j['model']
            assert (a['guidance']=='static-notes')==j['notes']
            row['attempt_id']=a['attempt_id']
            row['procedure_sha256']=a['guidance_sha256']
            row.update(task_revision=a['task_revision'],prompt_sha256=a.get('prompt_sha256'))
        assert a['status'] in ('submitted','unsubmitted','infrastructure_error')
        row.update(status=a['status'] if a['requests'] else 'preflight',success=a['success' if is_robot else 'outcome'],
            requests=a['requests'],decision_wall_s=a.get('wall' if is_robot else 'agent_wall_s'),
            stop=a.get('reason') or a.get('stop_reason') or a.get('error') or a.get('error_kind') or a.get('error_type'),
            http=a.get('http_status',a.get('http')),hashes={k:sha(p/k) for k in ['attempt.json','trace.jsonl','record.json']})
        if is_robot:row.update(layout=a['layout'],revision=1 if kind=='robots' and i<4 else 2,initial_success=a.get('initial'),source_sha256=a.get('source'))
        record=p/'record.json'
        if record.exists():
            r=read(record)
            if is_robot:
                assert r['seed']==j['seed'] and r['sealed']==(a['status']=='submitted')
                assert (r['sealed'] and r['native_success'])==row['success']
                row['sim_s']=r['sim_s']
                row['executed']=[dict(skill=e['action'],sim_s=e['after_sim_s'],passed=e['native_success']) for e in r['history']]
            else:
                e=r['evaluation']
                assert r['task_id']==j['task'] and a['outcome']==e['success']
                row.update(passed=e['passed'],required=e['required'],submit_s=r['wall_s'])
        elif row['status']=='submitted':raise RuntimeError('Missing record')
        trace=p/'trace.jsonl'
        row['turns']=[]
        for line in trace.read_text().splitlines() if trace.exists() else []:
            e=json.loads(line)
            u=e.get('usage',{})
            t=dict(turn=e['turn']+1,latency_s=e.get('latency' if is_robot else 'request_wall_s'),returned=e.get('model_returned'),
                  tokens=u.get('total_tokens'),input_tokens=u.get('prompt_tokens'),output_tokens=u.get('completion_tokens'))
            if is_robot:
                t.update(frame_sha256=e['sha256'],label=e.get('label'),hit=e.get('point'),skill=e.get('action'),feedback=e['feedback'],
                    controller_error=e.get('controller_error'))
                assert sha(p/f"{e['turn']:02}.png")==e['sha256']
                if 'label' in e:
                    obj=json.loads(e['text'].strip().removeprefix('```json').removesuffix('```').strip())
                    t.update(x=obj['x'],y=obj['y'])
                    x,y=round(t['x']*1023/1000),round(t['y']*639/1000)
                    hit=next((k for k,(_, (l,b,r,h)) in a['layout'].items() if l<=x<=r and b<=y<=h),None)
                    assert hit==t['hit']
                    if e['feedback']=='invalid JSON or fields':
                        assert i in [0,1] and t['skill']=='transfer_tube'
                        t['controller_error']='v1_mislabeled_controller_exception'
            else:
                act=e.get('action') or {}
                t.update(params={k:act[k] for k in ['x','y','to_x','to_y','steps','direction','seconds'] if k in act})
                t.update(elapsed_s=e['elapsed_s'],action=act.get('action'),invalid=e.get('action_error'),
                    frame_sha256=sha(p/f"frame-{e['turn']:03d}.png"))
            row['turns'].append(t)
        assert len(row['turns'])<=row['requests']
        if row['status']=='submitted':assert len(row['turns'])==row['requests']
    return data,plan
if __name__=='__main__':
    plan=read(D/'contact/plan.json')
    controls=[read(D/f'contact/{i}.json') for i in plan['seeds']]
    assert len(controls)==10 and sum(r['lower_tube']['check'] for r in controls)==8
    for r in controls:
        assert not r['initial']['check'] and r['release_tube']['check'] and r['withdraw']['check']
        for k,n in [('lower_tube',2),('release_tube',0),('withdraw',0)]:
            assert sum('pad' in part for part in r[k]['cap_contacts'])==n
    (OUT/'release-controls.json').write_text(json.dumps(dict(plan=plan,records=controls),indent=2)+'\n')
    for kind in ['paired','robots','procedure']:
        data,plan=scan(kind)
        status=collections.Counter(r['status'] for r in data)
        print(kind,status,'successes',sum(r.get('success')==True for r in data))
        print('models returned',collections.Counter(t.get('returned') for r in data for t in r.get('turns',[])))
        if 'pending' in status and '--preview' not in sys.argv:raise RuntimeError('Unfinished cohort')
        result=dict(cohort=kind,plan=plan,counts=status,attempts=data)
        if kind=='robots':
            result['initial_plan']=read(D/kind/'plan-v1.json')
            result['reference_checks']=[]
            for p in sorted((D/'validation').glob('*/attempt.json')):
                f=read(p)
                assert f['status']=='submitted' and f['success']
                result['reference_checks'].append(dict(seed=f['seed'],task=f['task'],success=True,sha256=sha(p)))
            assert len(result['reference_checks'])==4
        if kind=='procedure':
            main=read(OUT/'api-robots.json')['attempts']
            for row in data:
                if row['status']=='pending':continue
                other=main[row['baseline']]
                assert all(row[k]==other[k] for k in ('seed','method','model','task','layout','source_sha256'))
                from PIL import Image,ImageChops
                delta=ImageChops.difference(Image.open(D/kind/f"{row['cell']:02}"/'00.png'),Image.open(D/'robots'/f"{row['baseline']:02}"/'00.png'))
                assert delta.crop((700,0,1024,640)).getbbox() is None
                row['max_initial_pixel_delta']=max(hi for lo,hi in delta.getextrema())
        (OUT/('api-'+kind+'.json')).write_text(json.dumps(result,indent=2)+'\n')

