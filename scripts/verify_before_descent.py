"""Audit pre-descent position feedback, with conditional matched pauses."""
from pathlib import Path
from collections import defaultdict,Counter
import json,sys,math

data=Path(__file__).resolve().parents[1]/'dist/research'
path=data/'before-descent-20261220.json'
def audit(raw,target,partial=False):
    by=defaultdict(dict)
    for r in raw:
        tag=r['intervention']
        key=r['seed'],r['delay']
        assert key[0] in range(2601,2617) and key[1] in (200,225)
        assert tag in ('direct','align','pause') and tag not in by[key]
        assert r['source']==[318,-200] and r['target']==[target,200]
        assert r['branch']=='direct' and r['offset']==0 and not any(r['warnings'])
        ev=r['events']
        assert [e['skill'] for e in ev]==['reset','approach_tube','grip_tube','prefix','recenter','lift_tube','transfer_tube','lower_tube','release_tube','withdraw','submit','hold']
        assert ev[-1]['steps']-ev[-2]['steps']==500 and ev[-2]['submitted']
        for e in ev[-2:]:assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        by[key][tag]=r
    cases=[]
    for (s,d),g in sorted(by.items()):
        assert 'direct' in g
        a=g['direct']
        e=a['events'][6]
        flag=e['body_xy']>6
        if flag and len(g)<3 and partial:continue
        assert len(g)==1+2*int(flag)
        rows=[a,g.get('align',a),g.get('pause',a)]
        if flag:
            for r in rows[1:]:
                assert a['events'][:7]==r['events'][:7] and a['arm_sha256']==r['arm_sha256']
                c=r['correction']
                assert abs(math.hypot(c['dx'],c['dy'])-min(30,e['body_xy']))<1e-5
                assert c['after']['steps']-e['steps']==c['added']>0
            for k in ('added','dx','dy'):assert rows[1]['correction'][k]==rows[2]['correction'][k]
        ok=[r['events'][-2]['predicate'] for r in rows]
        held=[r['events'][-1]['predicate'] for r in rows]
        cases.append(dict(seed=s,ms=d*2,flag=flag,distance=e['body_xy'],added=rows[1]['correction']['added']*2,passed=ok,held=held,offsets=[r['correction'].get('after',e)['body_xy'] for r in rows]))
    if not partial:
        assert len(cases)==32 and len({r['arm_sha256'] for r in raw})==16
        assert len(raw)==32+2*sum(c['flag'] for c in cases)
    for ms in (400,450,0):
        c=Counter()
        for r in cases:
            if ms and ms!=r['ms']:continue
            a,b,w=r['passed']
            c.update(n=1,flag=int(r['flag']),direct=int(a),align=int(b),wait=int(w),gains=int(b and not a),losses=int(a and not b),added=r['added'],flip=int(r['held']!=r['passed']))
        print(ms,dict(c))
    return cases

def compare(routes,partial=False):
    by_route=[]
    for target,rs in zip([282,318],routes):
        print('destination x',target)
        cases=audit(rs,target,partial)
        by_route.append(cases)
    def index(rs):return {(r['seed'],r['delay']):r for r in rs if r['intervention']=='direct'}
    a,b=map(index,routes)
    for k in a.keys()&b.keys():
        assert a[k]['arm_sha256']==b[k]['arm_sha256']
        for i in (1,2):
            assert a[k]['events'][i]['qpos_sha256']==b[k]['events'][i]['qpos_sha256']
    if not partial:
        assert len(a)==len(b)==32
        for r in by_route:
            assert len(r)==32
            eligible=[x for x in r if x['flag']]
            print('offset fell, align and pause',*[sum(x['offsets'][i]<x['distance'] for x in eligible) for i in (1,2)],'of',len(eligible))
            print('changed starts',Counter(sum(int(x['passed'][1])-int(x['passed'][0]) for x in r if x['seed']==s) for s in range(2601,2617)))
        print('flags across slots',Counter((u['flag'],v['flag']) for u,v in zip(*by_route)))
        for i,label in enumerate(['direct','align','pause']):
            print('left vs right',label,Counter((u['passed'][i],v['passed'][i]) for u,v in zip(*by_route)))
    return by_route

if __name__=='__main__':
    if len(sys.argv)==1:
        d=json.loads(path.read_bytes())
        assert compare(d['routes'])==d['cases']
    else:
        routes=[[json.loads(f.read_bytes()) for f in sorted((Path(d)/'runs').glob('*.json'))] for d in sys.argv[1:3]]
        assert len(routes)==2
        partial='--partial' in sys.argv
        cases=compare(routes,partial)
        if '--export' in sys.argv:
            assert not partial
            path.write_text(json.dumps(dict(routes=routes,cases=cases),separators=(',',':'))+'\n')
