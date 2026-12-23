from pathlib import Path
from collections import Counter
import json,csv
P=Path(__file__).parent
def read(f):return json.loads((P/f).read_text())
def rows(f):return list(csv.reader((P/f).open()))
def ratio(xs):
 assert xs and all(x['status'] in ('submitted','unsubmitted') and (not x['success'] or x['status']=='submitted') for x in xs)
 return f"{sum(x['success'] for x in xs)}/{len(xs)}"
main=rows('table1.csv');arms=rows('table2.csv');science=rows('table3.csv');outcomes=rows('table4.csv')
names=[r[0] for r in main[1:]]
assert len(set(names))==10 and [r[0] for r in arms[1:]]==names[:9]
inst=list(csv.DictReader((P/'instrument-runs.csv').open()))
itasks=['eds-point','eds-area-maps','sem-scan','xrd-scan']
rtasks=['transfer','unscrew','pipette','thermal']
for x in inst:
 x['success']=int(x['success'])
 assert x['success'] in (0,1) and int(x['main'])==1
assert len(inst)==120 and {(r['agent'],r['task'],int(r['repeat'])) for r in inst}=={(m,t,n) for m in names for t in itasks for n in [1,2,3]}
gpt=read('gpt-api.json')
assert len(gpt)==84 and sorted(r['id'] for r in gpt)==list(range(84))
assert len({r['manifest'] for r in gpt})==84
for r in gpt:
 assert r['agent']==names[6+r['id']//28]
 assert r['requests']<=(14 if r['task'] in rtasks else 40)
 assert r['status'] in ['submitted','unsubmitted']
 assert not r['success'] or r['status']=='submitted'
 if r['task'] in itasks:
  y,=[x for x in inst if x['identifier']==r['manifest']]
  assert y['success']==r['success'] and y['status']==r['status'] and y['agent']==r['agent'] and y['task']==r['task'] and r['repeat']==int(y['repeat'])
  if r['status']=='submitted':assert r['success']==(set(r['required'])<=set(r['passed']))
for n in ['additional-runs.json','gemini.json']:
 data=read(n)
 src=data['attempts'] if n.startswith('additional') else [data]
 for x in inst:
  if x['source']!=n:continue
  a,=[a for a in src if a['manifest_sha256']==x['identifier']]
  assert x['status']==a['status'] and x['success']==a['success'] and a['repeat_or_seed']==int(x['repeat']) and a['task']==x['task']
  if a['status']=='submitted':assert a['success']==(set(a['required'])<=set(a['passed']))
pairs=read('paired.json')
assert len(pairs)==108
models=list(dict.fromkeys(r['model'] for r in pairs));assert len(models)==9
for r in pairs:
 for t in r['turns']:
  if not t['label']:continue
  x=round(t['x']*1023/1000);y=round(t['y']*639/1000)
  assert t['hit']==next((k for k,(_,(l,u,b,v)) in r['layout'].items() if l<=x<=b and u<=y<=v),None)
 if r['model'] in models[6:]:
  a,=[x for x in gpt if x['manifest']==r['manifest']]
  assert a['turns']==r['turns'] and a['success']==r['success']
for i,m in enumerate(models):
 cols=[]
 for task,g in [('transfer',False),('unscrew',False),('unscrew',True)]:
  for method in ['point','label']:
   panel=[r for r in pairs if (r['model'],r['task'],r['guided'],r['method'])==(m,task,g,method)]
   assert sorted(x['seed'] for x in panel)==[211,212]
   cols.append(ratio(panel))
 assert cols==arms[i+1][1:]
 assert main[i+1][1:3]==[cols[0],cols[2]]
for i,m in enumerate(names):
 obs=[r for r in inst if r['agent']==m]
 assert [ratio([r for r in obs if r['task']==t]) for t in itasks]==main[i+1][5:]
 w=sum(r['success'] for r in obs);u=sum(r['status']=='unsubmitted' for r in obs)
 assert outcomes[i+1]==[m,str(w),str(12-w-u),str(u)]
 if 6<=i<=8:
  for k,t in enumerate(rtasks):
   a=[r for r in gpt if r['agent']==m and r['task']==t and not r['guided'] and r['method']=='point']
   assert sorted(x['seed'] for x in a)==[211,212] and ratio(a)==main[i+1][1+k]
 else:
  for k,t in enumerate(rtasks[2:]):
   a=[r for r in read('new-trials.json')['trials'] if r['agent']==m and r['task']==t]
   assert sorted(x['seed'] for x in a)==[211,212] and ratio(a)==main[i+1][3+k]
for i,t in enumerate(itasks):assert ratio([r for r in inst if r['task']==t])==science[i+1][1]
sky=read('desktop.json')['runs']
for idx,t in enumerate(rtasks[:2]):
 a=[x['panel'] for x in sky if x['panel']['task']==t and x['panel']['condition']=='goal']
 assert ratio(a)==main[10][idx+1]
for q in ['point','label']:
 print(q,'recorded vs replayed',Counter((r['success'],r['counterfactual']) for r in pairs if r['method']==q))
print('Verified 200 main trials, 108 paired trials (36 shared with main), 84 GPT API trials, all four tables.')
archived=read('archived-instruments.json')
assert len(archived)==31
for r in inst:
 if r['source'] in ['additional-runs.json','gpt-api.json','gemini.json']:continue
 a,=[e for e in archived if e['attempt_id']==r['identifier']]
 assert a['status']==r['status'] and a.get('success',a.get('outcome'))==r['success']
 assert r['task']==a.get('task',a.get('task_id'))
 if r['agent']=='Skydive':assert a['client']=='Freefall' and a['repeat']==int(r['repeat']) and a['budget_s']==180
 else:assert a['model']==models[names.index(r['agent'])] and not a['notes']
miss=Counter()
for m in models:
 valid=[(r,t) for r in pairs if r['model']==m and not r['guided'] for t in r['turns'] if t['label']]
 hits=sum(t['hit']==t['label'] for r,t in valid)
 pixel_hits=sum(l<=t['x']<=right and u<=t['y']<=b for r,t in valid for l,u,right,b in [r['layout'][t['label']][1]])
 print(m, 'valid replies',len(valid),'hits on specified scale',hits,'hits in pixels',pixel_hits)
 miss[m]=len(valid)-hits
assert sum(miss.values())==174
assert sum(len([t for t in r['turns'] if t['label']]) for r in pairs if not r['guided'])==674
for steps in [False,True]:
 cap=[r for r in pairs if r['task']=='unscrew' and r['guided']==steps]
 assert len(cap)==36
 assert sum(r['layout'].get(r['turns'][0]['label'],[''])[0]=='open_grippers' for r in cap)==(36 if steps else 9)
 if steps:
  missed=[r for r in cap if r['method']=='point' and r['turns'][0]['hit']!=r['turns'][0]['label']]
  assert len(missed)==6 and not any(r['success'] for r in missed)
diffraction=[r for r in gpt+read('additional-runs.json')['attempts'] if r['task']=='xrd-scan' and r['model'] in ('qwen4-max','gpt-6.3-astra') and r['status']=='submitted']
assert len(diffraction)==6
for r in diffraction:
 assert set(r['required'])-set(r['passed'])=={'S4'}
 assert (r['save_settings']['start_angle'],r['save_settings']['end_angle'])==(5,80)

# Additional diffraction runs are outside the main comparison.
cue=read('angle-guidance.json')['trials']
assert len(cue)==6 and {(r['model'],r['repeat']) for r in cue}=={(m,i) for m in ('qwen4-max','gpt-6.3-astra') for i in (1,2,3)}
assert len({r['guidance_sha256'] for r in cue})==1
for r in cue:
 assert r['budget_s']==180 and r['max_requests']==40
 if r['status']=='submitted':
  assert r['success'] and set(r['passed'])==set(r['required']) and len(r['required'])==9
  assert r['model']=='gpt-6.3-astra' and '#btn-start-dw' in [s[1] for s in r['operations']]
  assert (r['save_settings']['start_angle'],r['save_settings']['end_angle'])==(5,80)
 else:
  assert r['status']=='unsubmitted' and not r['success']
  if r['model']=='qwen4-max':assert r['requests']==40 and r['stop_reason']=='request_budget'
  else:assert r['agent_wall_s']>=180 and r['stop_reason']=='wall_budget'
assert sum(r['success'] for r in cue)==2
print('Verified the six additional diffraction trials.')
