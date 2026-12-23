"""Score instructed clicks on two new robot views and two button positions."""
import json,sys
from hashlib import sha256
from pathlib import Path
from itertools import product
from verify_coordinates import ROOT, match, read
from replay_decoder_transfer import calibrate

out=ROOT/'row-test-20261220.json'
models=['glm-5.4','qwen4-max','deepseek-v4.1-flash-1214']
tasks=['transfer','unscrew']
def export(folder):
    plan=folder/'plan.json'
    digest=sha256(plan.read_bytes()).hexdigest()
    assert digest=='6aec898d8b320f8fa23655cca8d8155b772917e9ba19cf9bacaa6ad35b5e7037'
    jobs=read(plan)['jobs']
    rows=[]
    starts=list(map(json.loads,(folder/'starts.jsonl').read_text().splitlines()))
    responses=list(map(json.loads,(folder/'attempts.jsonl').read_text().splitlines()))
    assert len(jobs)==len(responses)==len(starts)==24
    for i,(j,s,r) in enumerate(zip(jobs,starts,responses)):
        assert s['cell']==i==r['cell'] and r['status']=='response'
        assert s['model']==r['model']==j['model']==r['returned']
        assert sha256((folder/'matched'/j['file']).read_bytes()).hexdigest()==j['sha256']
        row={k:j[k] for k in ['model','task','scene','row','skill','camera','panel','pose','sha256']}
        row.update(answer=json.loads(r['text']),tokens=r['usage']['total_tokens'])
        rows.append(row)
    return dict(plan_sha256=digest,rows=rows)

def audit(data):
    rows=data['rows']
    layouts=read(ROOT/'coordinates-20261220/screens.json')['layouts']
    fit=calibrate()
    keys=['model','task','scene','row']
    cases={tuple(r[k] for k in keys):r for r in rows}
    assert len(rows)==24 and set(cases)==set(product(models,tasks,(241,242),(2,8)))
    for mode in ['normalized','selected']:
        total=0
        for m in models:
            unit='normalized' if mode=='normalized' else fit[m,211]['choice']
            subset=[r for r in rows if r['model']==m]
            hits={}
            for r in subset:
                base=layouts[r['task']+'211']
                assert base['B'][0]==r['skill']
                board={k:[v[0],v[1]] for k,v in base.items()}
                if r['row']==8:
                    board['B'][1],board['H'][1]=board['H'][1],board['B'][1]
                hits[r['task'],r['scene'],r['row']]=int(match(board,r['answer'],unit)=='B')
            prior=sum(hits[t,s,p] for t,p in zip(tasks,[8,2]) for s in [241,242])
            discord=sum(hits[t,241,p]!=hits[t,242,p] for t,p in product(tasks,[2,8]))
            n=sum(hits.values())
            total+=n
            print(mode,m,unit,n,'letter',sum(r['answer']['button']=='B' for r in subset),
                  'prior/other',prior,n-prior,'scene changes',discord,'tokens',sum(r['tokens'] for r in subset))
        print(mode,total)
    for k,fields,count in [('camera',['task','scene'],4),('pose',['task','scene'],4),
                           ('panel',['task','row'],4),('sha256',['task','scene','row'],8)]:
        assert len({r[k] for r in rows})==len({tuple(r[f] for f in fields+[k]) for r in rows})==count
    print('tokens',sum(r['tokens'] for r in rows))

if __name__=='__main__':
    data=export(Path(sys.argv[1])) if len(sys.argv)>1 else read(out)
    audit(data)
    if len(sys.argv)>1:out.write_text(json.dumps(data,indent=1)+'\n')
