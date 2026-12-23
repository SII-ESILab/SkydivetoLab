"""Evaluate a per-operation two-layout choice on a different scene or rotation."""
from collections import Counter
from itertools import product
import json
from verify_interventions import DATA, read, buttons

source=read(DATA/'button-swap-20261220.json')
def evaluate():
    hit={}
    for response in source['rows']:
        screen=source['screens'][response['screen']]
        row=screen['order'].index(screen['target'])
        ans=response['answer']
        assert ans['button']==screen['target']
        x=round(ans['x']*1023/1000)
        y=round(ans['y']*639/1000)
        hit[screen['skill'],screen['scene'],screen['rotate'],screen['swap'],response['block']]=int(
            711<=x<=1007 and 40+66*row<=y<=97+66*row)
    assert len(hit)==96 and sum(hit.values())==71
    operations=sorted({k[0] for k in hit})
    cells=list(product(operations,[211,212],[0,1]))
    def hits(k,m):return sum(hit[k+(m,j)] for j in range(3))
    for factor in ['scene','rotation','both']:
        counts=Counter()
        rows=[]
        for op,v,r in cells:
            source_cell=(op,423-v if factor!='rotation' else v,1-r if factor!='scene' else r)
            test=(op,v,r)
            train=[hits(source_cell,m) for m in (0,1)]
            base,swap=[hits(test,m) for m in (0,1)]
            choose=int(train[1]>train[0])
            selected=(base,swap)[choose]
            # One rule across operations before the target command is known.
            common=int(sum(hits((other,)+source_cell[1:],1)-hits((other,)+source_cell[1:],0)
                           for other in operations)>0)
            counts['common']+=(base,swap)[common]
            counts.update(base=base,swap=swap,selected=selected,oracle=max(base,swap),gains=max(0,selected-base),
                          losses=max(0,base-selected),switched=choose,ties=int(train[0]==train[1]))
            rows.append([op,v,r,base,swap,choose,selected,common])
        assert counts['base']==37 and counts['swap']==34 and counts['oracle']==46
        assert counts['selected']==counts['base']+counts['gains']-counts['losses']
        print(factor,dict(counts))
        for op in operations:
            print(op,[sum(t[i] for t in rows if t[0]==op) for i in [3,4,6]])
        for v in (211,212):
            print('held camera',v,[sum(t[i] for t in rows if t[1]==v) for i in [3,4,6]])
if __name__=='__main__':
    buttons(source)
    evaluate()
