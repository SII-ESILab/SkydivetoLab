"""Replay aggregation on existing DeepSeek responses. No requests or robot actions."""
import json
from itertools import combinations
from statistics import median
from verify_coordinates import ROOT, read

def compare(group, points, rect, scene, skill, row):
    def hit(x,y):
        l,t,r,b=rect
        return int(l<=x<=r and t<=y<=b)
    triples=[]
    for ids in combinations(range(len(points)),3):
        pairs=[points[i] for i in ids]
        good=sum(hit(*p) for p in pairs)
        mid=[median(axis) for axis in zip(*pairs)]
        avg=[round(sum(axis)/3) for axis in zip(*pairs)]
        triples.append(dict(blocks=ids,hits=good,median=hit(*mid),average=hit(*avg)))
    return dict(group=group,scene=scene,skill=skill,row=row,trials=triples)

def pixel(a,units):
    return (round(a['x']*1023/1000),round(a['y']*639/1000)) if units=='normalized' else (a['x'],a['y'])

def study():
    source=ROOT/'coordinates-20261220'
    base=read(source/'screens.json')
    reps=read(source/'repeats.json')['rows']
    cells=[]
    for r in base['rows']:
        if r['model']!='deepseek-v4.1-flash-1214':continue
        rows=sorted([q for q in reps if q['source']==r['cell']],key=lambda q:q['block'])
        assert [v['block'] for v in rows]==[0,1,2,3] and all(v['sha256']==r['sha256'] for v in rows)
        box=base['layouts'][r['task']+str(r['menu'])][r['target']][1]
        cells.append(compare(r['units'],[pixel(q['answer'],r['units']) for q in rows],box,r['scene'],r['skill'],ord(r['target'])-64))
    swaps=read(ROOT/'button-swap-20261220.json')
    for s in swaps['screens']:
        rows=sorted([q for q in swaps['rows'] if q['screen']==s['id']],key=lambda q:q['block'])
        assert [v['block'] for v in rows]==[0,1,2]
        i=s['order'].index(s['target'])
        cells.append(compare(['base','moved'][s['swap']],[pixel(v['answer'],'normalized') for v in rows],
            (711,40+66*i,1007,97+66*i),s['scene'],s['skill'],i+1))
    assert len(cells)==64
    return cells

def summarize(cells):
    for label,groups in [('Grid',['normalized']),('Pixels',['pixels']),('Swap',['base','moved']),('Base',['base']),('Moved',['moved'])]:
        for scene in [None,211,212]:
            rows=[r for c in cells if c['group'] in groups and (scene is None or c['scene']==scene) for r in c['trials']]
            hits=sum(t['hits'] for t in rows)
            mid=sum(t['median'] for t in rows)
            avg=sum(t['average'] for t in rows)
            possible=sum(t['hits']>0 for t in rows)
            diff=sum(t['median']!=(t['hits']>=2) for t in rows)
            print(label,scene,len(rows),hits,mid,avg,possible,diff,[sum(t['hits']==i for t in rows) for i in range(4)])

if __name__=='__main__':
    summarize(study())
