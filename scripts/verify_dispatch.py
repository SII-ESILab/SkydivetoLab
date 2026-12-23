"""Audit recorded traces and recompute the buttons used for every dispatch rule."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'dist/research'
data=root/'screen-20261220'
report=json.loads((root/'dispatch-20261220.json').read_bytes())
plan=report['plan']
items={(r['source'],r['cell']):r for r in report['runs']}
pixels={(r['source'],r['cell']):r for r in report['glm_pixels']}
assert len(items)==len(report['runs'])==72 and len(pixels)==len(report['glm_pixels'])==12
totals=defaultdict(Counter)
counts=Counter()
rejections=Counter()
for tag,digest in plan['sources'].items():
    source=data/f'api-{tag}.json'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    for row in json.loads(source.read_bytes())['attempts']:
        key=(tag,row['cell'])
        item=items[key]
        assert item["turn_count"]==len(row["turns"])
        assert item['model']==row['model'] and item['seed']==row['seed']
        assert item['origin']==row['method'] and item['task']==row['task']
        assert item['source']==tag and item['cell']==row['cell'] and item['match']
        assert set(item['results'])=={'label','gap','point'}
        counts['verified']+=1
        counts['simulations']+=item['simulations']
        layout=row['layout']
        arms=dict(item['results'])
        grp=(tag,row['task'],row['method'])
        totals[grp]['n']+=1
        if row['model']=='glm-5.4':
            arms['raw']=pixels[key]['as_pixels']
            if pixels[key]['same_schedule']:
                assert arms['raw']==arms[pixels[key]['same_schedule']]
            else:
                assert key==('robots',32)
        counts['gap_changed']+=arms['gap']['events']!=arms['point']['events']
        counts['gap_outcome']+=arms['gap']['success']!=arms['point']['success']
        schedules=set()
        for mode,record in arms.items():
            totals[grp][mode]+=record['success']
            if mode!='raw':
                schedules.add(tuple((t['turn'],t['skill']) for t in record['events']))
            events=iter(record['events'])
            passed=False
            submitted=False
            previous=0
            accepted=[]
            for turn in row['turns']:
                key=turn['label']
                if not key:
                    assert not turn['skill'] and not turn['hit']
                    continue
                x=round(1023*turn['x']/1000)
                y=round(639*turn['y']/1000)
                if mode=='raw':x,y=turn['x'],turn['y']
                matched=[name for name,(_, (l,t,r,b)) in layout.items() if l<=x<=r and t<=y<=b]
                if mode!='raw':assert matched==([turn['hit']] if turn['hit'] else [])
                if mode=='gap' and not matched:
                    for i, (name,(_, (l,t,r,b))) in enumerate(sorted(layout.items())):
                        if l<=x<=r and (t-4 if i else t)<=y<=(b+4 if i+1<len(layout) else b):
                            matched.append(name)
                    assert len(matched)<=1
                selected=key if mode=='label' else matched[0] if matched else None
                if not selected:
                    if mode==row['method']:assert turn['skill'] is None
                    continue
                ev=next(events)
                assert ev['turn']==turn['turn'] and ev['skill']==layout[selected][0]
                assert ev['sim_s']>=previous
                previous=ev['sim_s']
                passed=ev['passed']
                if mode==row['method']:
                    assert ev['skill']==turn['skill']
                    if turn['controller_error']=='v1_mislabeled_controller_exception':
                        assert ev['error']=='AttributeError'
                    else:
                        assert ev['error']==turn['controller_error']
                    if ev['error']:rejections[tag,turn['controller_error'],ev['error']]+=1
                    else:accepted.append({k:ev[k] for k in ('skill','sim_s','passed')})
                if ev['skill']=='submit':
                    assert ev['error'] is None
                    submitted=True
                    break
            assert next(events,None) is None
            assert submitted==record['submitted'] and (submitted and passed)==record['success']
            if mode==row['method']:
                assert accepted==row['executed']
                assert (row['status']=='submitted')==submitted and row['success']==record['success']
            if row['task']=='transfer' and mode!='raw':
                trace=item['positions'][mode]
                assert [r[0] for r in trace]==[0]+[ev['turn'] for ev in record['events']]
                for (_,xy,z,cap,offset),ev in zip(trace[1:],record['events']):
                    assert (xy<15 and 829<z<831)==ev['passed']
                if mode==row['method']:
                    counts['live_cap_only']+=int(cap<15<=xy)
                    counts['live_body_only']+=int(xy<15<=cap)
            if mode=='raw':
                counts['glm_raw']+=record['success']
                counts['glm_traces']+=1
        assert len(schedules)==item['simulations']
assert counts['verified']==72 and counts['simulations']==125
assert counts['gap_changed']==18 and counts['gap_outcome']==0
assert counts['glm_traces']==12 and counts['glm_raw']==3
assert all(v['n']==12 for v in totals.values()) and len(totals)==6
assert sum(v['label']-v['point'] for k,v in totals.items() if k[2]=='label')==11
assert sum(v['label']-v['point'] for k,v in totals.items() if k[2]=='point')==1
print(counts)
print('Errors under the original rule',rejections)
for group,v in sorted(totals.items()):print(*group,'XY, gap, ID',v['point'],v['gap'],v['label'])
