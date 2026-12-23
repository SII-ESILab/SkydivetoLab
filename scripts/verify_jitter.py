"""Check how one displaced click affects an archived robot sequence."""
import json
import sys
from collections import Counter
from pathlib import Path
from fractions import Fraction
from replay_jitter import events, plans, records, read, variants

SOURCE=Path(__file__).resolve().parents[1]/'dist/research/point-jitter-20261220.json'
RADII=(1,2,4,8)


def check(new):
    used=set()
    total={k:Counter() for k in RADII}
    combos=Counter()
    fractions={}
    altered=[]
    for tag,r,old,known,extra in records():
        zero=tuple(events(old['point']))
        base=old['point']['success']
        for i,s in enumerate(extra):
            key=f"{tag}-{r['cell']:02d}-{i:02d}"
            used.add(key)
            rec=new[key]
            assert s==tuple(events(rec))
            assert rec['submitted'] and rec['success']==rec['events'][-1]['passed']
            known[s]=rec
        def score(seq):
            if not seq or seq[-1][1]!='submit':
                return False
            return known[seq]['success']
        assert score(zero)==base
        for k in RADII:
            one=plans(r,k,True)
            a=total[k]
            a['change']+=len(one)>1
            a['edits']+=len(one)-1
            a['lost']+=base and any(not score(s) for s in one)
            a['gained']+=not base and any(score(s) for s in one)
            if k==8:
                for s in one:
                    if score(s)!=base:altered.append((tag,r['cell'],sorted(set(zero)-set(s)),sorted(set(s)-set(zero))))
            if not base:
                continue
            a['passes']+=1
            combined=plans(r,k,False)
            if len(combined)==1:
                assert set(combined)=={zero}
                continue
            assert (tag,r['cell'])==('robots',3)
            if k==8:
                for seq in combined:
                    pair=(3 in dict(seq),4 in dict(seq))
                    combos[pair]+=1
                    assert score(seq)==all(pair)
            wins=sum(w for s,(_,w) in combined.items() if score(s))
            draws=sum(w for _,w in combined.values())
            fixed=[score(s) for s,bias in variants((tag,r,None,old))[0].items() for x,y in bias if x==0 and abs(y)<=k]
            fractions[k]=[str(Fraction(sum(fixed),len(fixed))),str(Fraction(wins,draws))]
    assert len(used)==64 and used==set(new)
    assert combos=={(a,b):10 for a in [False,True] for b in [False,True]}
    assert fractions=={2:['1','1'],4:['7/9','64/81'],8:['7/17','144/289']}
    assert sorted(altered)==[('robots',3,[(3,'lift_tube')],[]),('robots',3,[(4,'transfer_tube')],[])]
    for k,n,m in zip(RADII,[14,18,25,28],[17,31,68,123]):
        assert total[k]==dict(passes=22,change=n,edits=m,lost=int(k>=4),gained=0)
        print(k,dict(total[k]),fractions.get(k,['1','1']))
    print('Lift, Transfer, schedules',dict(combos))
    print('Single changes affecting completion',altered)


if __name__=='__main__':
    if len(sys.argv)>1:
        data={f.stem:read(f) for f in sorted(Path(sys.argv[1]).glob('*.json'))}
        check(data)
        if len(sys.argv)>2:
            Path(sys.argv[2]).write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        check(read(SOURCE))
