"""Average points from distinct draw blocks. Each unordered pair occurs twice."""
import json
from itertools import permutations
from pathlib import Path

source=Path(__file__).resolve().parents[1]/'dist/research/button-swap-20261220.json'
d=json.loads(source.read_bytes())
screens={(s['skill'],s['scene'],s['rotate'],s['swap']):s for s in d['screens']}
answers={(r['screen'],r['block']):r['answer'] for r in d['rows']}
assert len(screens)==32 and len(answers)==96
def row(s):
    return s['order'].index(s['target'])
def point(s,b):
    a=answers[s['id'],b]
    assert a['button']==s['target']
    return round(a['x']*1023/1000),round(a['y']*639/1000)
trials=[]
for (skill,scene,rot,sw),s in screens.items():
    for i,j in permutations(range(3),2):
        x,y=point(s,i)
        scores={}
        for label,s2 in zip(['same','camera','rotation','both','exchange'],[s,screens[skill,423-scene,rot,sw],screens[skill,scene,1-rot,sw],screens[skill,423-scene,1-rot,sw],screens[skill,scene,rot,1-sw]]):
            shift=(row(s)-row(s2))*66
            assert (shift!=0)==(label=='exchange') and s2['target']==s['target']
            u,v=point(s2,j)
            xx,yy=round((x+u)/2),round((y+v+shift)/2)
            scores[label]=711<=xx<=1007 and 40<=yy-row(s)*66<=97
        trials.append(dict(skill=skill,scene=scene,sw=sw,i=i,j=j,scores=scores))
assert len(trials)==192
for key in ['all','scene','skill','sw']:
    for val in sorted(set(t.get(key,0) for t in trials)):
        rows=[t['scores'] for t in trials if t.get(key,0)==val]
        diffs={k:[sum(t[k] for t in rows),sum(t[k] and not t['same'] for t in rows),sum(t['same'] and not t[k] for t in rows)] for k in rows[0]}
        if key=='all':
            assert diffs==dict(same=[164,0,0],camera=[164,15,15],rotation=[176,22,10],both=[172,21,13],exchange=[172,20,12])
        if key=='sw':
            assert diffs['rotation']==[[88,5,5],[88,17,5]][val]
        print(key,val,len(rows),diffs)
