"""Follow-up after observing difficulty with cap removal. Same panels, budget and dispatch."""
from pathlib import Path
import json,sys,subprocess,time
import robot_binding as rb

note = """\nOperating procedure for this task. Open grippers. Approach the cap and grip the cap. Lift to the workspace. Support the tube, then grip the tube. Unscrew the cap and submit. Follow these steps in order, using the feedback to continue where you left off."""
root=Path(sys.argv[1]).resolve()
root.mkdir(exist_ok=True,parents=True)
base=root.parent/'robots'
schedule=rb.schedule()
schedule['jobs']=[dict(j,baseline=i) for i,j in enumerate(schedule['jobs']) if j['task']=='unscrew']
schedule.update(revision='v2 throughout',prompt=rb.prompt+note,procedure=note,
    quota='Across instruments, robots and procedure. No start at 460 Gemini calls or 825000 estimated tokens per other provider.',
    protocol='Exploratory follow-up after interim inspection. Ordered skills given in text without coordinates or letters. Same task, seed, menu, budget and binding as the matched baseline. Run only after all eight baseline cells for this model.')
schedule['sha256'][Path(__file__).name]=rb.digest(Path(__file__))
plan=root/'plan.json'
if not plan.exists():plan.write_text(json.dumps(schedule,indent=2))
assert schedule==json.loads(plan.read_text())
if len(sys.argv)>2:
    i=int(sys.argv[2])
    rb.prompt=schedule['prompt']
    rb.run(root/f'{i:02}',schedule['jobs'][i])
    sys.exit()
while not (root/'STOP').exists():
    waiting=False
    ready=False
    for i,j in enumerate(schedule['jobs']):
        d=root/f'{i:02}'
        m=j['model']
        if d.exists() or (root/(m+'.stop')).exists():continue
        attempts=[json.loads(p.read_text()) for p in base.glob('*/attempt.json')]
        if sum(x['model']==m and x['status'] in ('submitted','unsubmitted') for x in attempts)<8:
            waiting=True
            continue
        tokens,calls=rb.used(base,m)
        for p in root.glob('*/attempt.json'):
            a=json.loads(p.read_text())
            if a['model']!=m:continue
            calls+=a['requests']
            trace=p.with_name('trace.jsonl')
            rows=trace.read_text().splitlines() if trace.exists() else []
            tokens+=sum(json.loads(l)['usage'].get('total_tokens') or 4000 for l in rows)+4000*(a['requests']-len(rows))
        if (calls>=460 if m==rb.GEMINI else tokens>=825000):
            (root/(m+'.stop')).write_text('quota')
            continue
        if (root/'STOP').exists():sys.exit()
        if int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))<1550000:
            waiting=True
            break
        d.mkdir()
        with (d/'log').open('w') as f:
            ret=subprocess.run([sys.executable,__file__,str(root),str(i)],stdout=f,stderr=f)
        a=json.loads((d/'attempt.json').read_text())
        print(i,m,j['method'],a['status'],a['success'],a['requests'],flush=True)
        if ret.returncode or a.get('http') in (400,401,403,404,429):
            (root/(m+'.stop')).write_text(str(i))
        ready=True
    if not waiting:break
    if not ready:time.sleep(10)

