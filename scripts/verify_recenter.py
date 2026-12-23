"""Check three actions after an identical interrupted transfer, paired by arm and route."""
import json
from pathlib import Path
from statistics import median
import sys

DATA=Path(__file__).resolve().parents[1]/'dist/research'
MODES=('immediate','wait','recenter')
ROUTES=[
    (1901,4,(282,-200),(318,200)), (1901,4,(318,-200),(282,200)),
    (2001,2,(318,-164),(282,236)), (2001,6,(318,-236),(282,164))
]

def check(rows,old,partial=False):
    grid={}
    arms={}
    outputs=[]
    for r in old+rows:
        s=r['seed']
        k=next(i for i,(start,c,src,dst) in enumerate(ROUTES)
               if s in range(start,start+8) and r['cell']==c and r['source']==list(src) and r['target']==list(dst))
        m=r.get('mode','immediate')
        assert (s,k,m) not in grid and m in MODES
        assert r['delay']==150 and r['source_sha256']==old[0]['source_sha256']
        assert r['arm_sha256']==arms.setdefault(s,r['arm_sha256'])
        a=r['events']
        assert 'abort' not in r and not any(r['warnings'])
        assert not any(e['error'] or e['resets'] for e in a)
        assert a[3]['steps']-a[2]['steps']==150 and a[3]['skill']=='prefix'
        assert [e['skill'] for e in a]==[e['skill'] for e in old[0]['events'][:4]]+([] if m=='immediate' else [m])+[e['skill'] for e in old[0]['events'][4:]]
        if m!='immediate':
            assert a[4]['steps']-a[3]['steps']==r['repair_steps']>0
        assert a[-1]['steps']-a[-2]['steps']==500 and a[-2]['submitted']
        for e in a[-2:]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        grid[s,k,m]=r
    for k,(start,c,src,dst) in enumerate(ROUTES):
        runs=[]
        for s in range(start,start+8):
            if partial and not all((s,k,m) in grid for m in MODES):
                continue
            ref,w,b=(grid[s,k,m] for m in MODES)
            assert ref['events'][:4]==w['events'][:4]==b['events'][:4]
            assert w['repair_steps']==b['repair_steps'] and w['before_mm']==b['before_mm']
            assert ref['contact']==w['contact']==b['contact']
            result=[]
            for m,r in zip(MODES,(ref,w,b)):
                e=r['events']
                result.append(dict(mode=m,passed=e[-2]['predicate'],held=e[-1]['predicate'],
                    gap=e[3 if m=='immediate' else 4]['separation'],offset=round(r.get('after_mm',w['before_mm']),6),
                    added_ms=r.get('repair_steps',0)*2,height=e[-2]['height']))
            runs.append(dict(seed=s,results=result))
        outputs.append(dict(source=src,target=dst,runs=runs))
        if not runs:continue
        print(src,dst,len(runs))
        for i,m in enumerate(MODES):
            a=[r['results'][i] for r in runs]
            print(m,sum(v['passed'] for v in a),'flips',sum(v['passed']!=v['held'] for v in a),
                  'median gap,offset',*(round(median(v[q] for v in a),3) for q in ['gap','offset']),
                  'added ms',sorted(set(v['added_ms'] for v in a)))
            if i!=2:
                print('return gains,losses',*[sum(int(r['results'][2]['passed'])-int(r['results'][i]['passed'])==z for r in runs) for z in (1,-1)])
    if not partial:
        assert len(grid)==96 and len(set(arms.values()))==16 and len(rows)==80
    return json.loads(json.dumps(outputs))

if __name__=='__main__':
    file=DATA/'recenter-20261220.json'
    old=[r for r in json.loads((DATA/'rack-rows-20261220.json').read_text())['runs'] if r['seed']>=1901 and r['delay']==150]
    if len(sys.argv)==1:
        data=json.loads(file.read_text())
        assert check(data['runs'],old)==data['routes']
    else:
        rows=[json.loads(f.read_text()) for p in sys.argv[1:] if not p.startswith('--') for f in sorted((Path(p)/'runs').glob('*.json'))]
        res=check(rows,old,'--partial' in sys.argv)
        if '--export' in sys.argv:
            assert '--partial' not in sys.argv
            file.write_text(json.dumps(dict(runs=rows,routes=res),separators=(',',':'))+'\n')

