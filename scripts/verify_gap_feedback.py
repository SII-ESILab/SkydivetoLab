"""Audit a fixed gap rule on matched fork states, using only public measurements."""
from collections import defaultdict,Counter
from pathlib import Path
import json,sys

base=Path(__file__).resolve().parents[1]/'dist/research'
out=base/'gap-feedback-20261220.json'
branches=('direct','move','wait')
runs=[range(2301,2309),range(2401,2417)]
def historical():
    d=json.loads((base/'return-offset-20261220.json').read_bytes())
    for i in [1,0,2]:
        vals=[(r['gap'][i]>=4,not r['passed'][i]) for g in d['groups'] for r in g['matched']]
        assert len(vals)==32
        print('Previous',('past','center','short')[i],sum(pred==failed for pred,failed in vals),'of 32',Counter(vals))

def audit(raw,partial=False,starts_by_group=None):
    cohorts=starts_by_group or runs
    by=defaultdict(dict)
    arms={}
    for r in raw:
        s,d,b=r['seed'],r['delay'],r['branch']
        assert any(s in cohort for cohort in cohorts) and d in [200,225] and b in branches and b not in by[s,d]
        assert r['source']==[318,-200] and r['target']==[282,200] and r['offset']==0
        assert r['arm_sha256']==arms.setdefault(s,r['arm_sha256'])
        assert not sum(r['warnings']) and 'abort' not in r
        ev=r['events']
        assert [e['skill'] for e in ev]==['reset','approach_tube','grip_tube','prefix','recenter']+([] if b=='direct' else [b])+['lift_tube','transfer_tube','lower_tube','release_tube','withdraw','submit','hold']
        assert ev[3]['steps']-ev[2]['steps']==d and ev[4]['steps']-ev[3]['steps']==r['repair_steps']
        assert r['flag']==(ev[4]['separation']>=4)
        assert r['added']==(0 if b=='direct' else ev[5]['steps']-ev[4]['steps'])
        assert ev[-1]['steps']==ev[-2]['steps']+500 and ev[-2]['submitted']
        for e in ev[-2:]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        by[s,d][b]=r
    assert len(arms)==len(set(arms.values()))
    if not partial:assert len(raw)==6*sum(map(len,cohorts))
    result=[]
    for starts in cohorts:
        matrix=Counter()
        choices=defaultdict(Counter)
        records=[]
        for (s,d),a in sorted(by.items()):
            if s not in starts or len(a)<3:continue
            v=a['direct']
            for r in a.values():
                assert r['events'][:5]==v['events'][:5] and r['source_sha256']==v['source_sha256']
            assert a['move']['added']==a['wait']['added']>0
            initial=v['events'][4]
            flag=v['flag']
            end=[a[b]['events'][-2] for b in branches]
            held=[a[b]['events'][-1]['predicate'] for b in branches]
            ok=[e['predicate'] for e in end]
            matrix[flag,not ok[0]]+=1
            policies=[*branches,'if_move','if_wait']
            for k,j in zip(policies,[0,1,2,int(flag),2*int(flag)]):
                choices[k].update(n=1,passed=int(ok[j]),gain=int(ok[j] and not ok[0]),loss=int(not ok[j] and ok[0]),delay=2*a[branches[j]]['added'],flip=int(ok[j]!=held[j]))
            records.append(dict(seed=s,ms=d*2,pads=initial['pads'],gap=initial['separation'],flag=flag,
                           delay=2*a['move']['added'],passed=ok,held=held,height=[e['height'] for e in end]))
        print(starts,'prediction vs actual failure',matrix)
        for k,c in choices.items():print(k,dict(c))
        for flag in (True,False):
            sub=[r for r in records if r['flag']==flag]
            diff=[r['passed'][1]-r['passed'][2] for r in sub]
            print('flag',flag,'n',len(sub),'move vs wait, gains',diff.count(1),'losses',diff.count(-1))
        result.append(dict(start=starts.start,cases=records))
    return result

if __name__=='__main__':
    historical()
    if len(sys.argv)>1:
        rows=[json.loads(p.read_bytes()) for d in sys.argv[1:3] for p in sorted((Path(d)/'runs').glob('*.json'))]
        groups=audit(rows,'--partial' in sys.argv)
        if '--export' in sys.argv:
            assert '--partial' not in sys.argv
            out.write_text(json.dumps(dict(groups=groups,runs=rows),separators=(',',':'))+'\n')
    else:
        data=json.loads(out.read_bytes())
        assert audit(data['runs'])==data['groups']
