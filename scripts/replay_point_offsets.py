from replay_decoder_transfer import jobs,events
from pathlib import Path
import json
def sequences(row):
    turns=[]
    for t in row['turns']:
        if t['label']:
            turns.append((t['turn'],round(t['x']*1023/1000),round(t['y']*639/1000)))
    def decode(dx,dy):
        seq=[]
        for k,x,y in turns:
            for skill,(l,t,r,b) in row['layout'].values():
                if l<=x+dx<=r and t<=y+dy<=b:
                    seq.append((k,skill))
                    if skill=='submit':return tuple(seq)
                    break
        return tuple(seq)
    choices={}
    for dy in range(-8,9):
        for dx in range(-8,9):choices.setdefault(decode(dx,dy),[]).append((dx,dy))
    return choices
def variants(job):
    tag,r,spec,old=job
    current=sequences(r)
    assert (0,0) in current[tuple(events(old['point']))]
    return current,[s for s in current if all(s!=tuple(events(record)) for record in old.values())]


def pending():
    for job in jobs():
        tag,row,_,_=job
        _,extra=variants(job)
        for k,seq in enumerate(extra):
            yield f"{tag}-{row['cell']:02d}-{k:02d}",row,seq


def replay(row,seq):
    from replay_dispatch import simulate
    by_turn=dict(seq)
    steps=[by_turn.get(i+1) for i in range(len(row['turns']))]
    try:
        r=simulate(row,steps)
    except AssertionError as exc:
        if not str(exc).startswith('Near unreachable:'):raise
        r=dict(abort='ik_unreachable',requested=seq,submitted=False,success=None)
    assert tuple(events(r))==seq
    return r


if __name__=='__main__':
    import gc,sys
    folder=Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    n,part=map(int,sys.argv[2:4]) if len(sys.argv)>2 else (1,0)
    for i,(key,row,seq) in enumerate(pending()):
        if (folder/'STOP').exists():break
        f=folder/(key+'.json')
        if i%n!=part or f.exists():continue
        result=replay(row,seq)
        f.with_suffix('.part').write_text(json.dumps(result)+'\n')
        f.with_suffix('.part').replace(f)
        print(key,result.get('abort','done'),result['success'],flush=True)
        gc.collect()
