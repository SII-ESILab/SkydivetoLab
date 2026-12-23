"""Cross terminal and other mismatches, then edit one turn of each fixed trace."""
from pathlib import Path
from collections import Counter
import sys,gc,json
from verify_jitter import records,read,SOURCE,events
from replay_point_offsets import replay

def plans(row):
    actions=[]
    diff=[]
    for t in row['turns']:
        pair=tuple(row['layout'][t[k]][0] if t[k] else None for k in ['hit','label'])
        if not t['label']:assert pair==(None,None)
        actions.append((t['turn'],pair))
        if pair[0]!=pair[1]:diff.append(t['turn'])
    def seq(other,terminal,flip=None):
        out=[]
        for turn,pair in actions:
            ix=terminal if 'submit' in pair else other
            a=pair[ix^(turn==flip)]
            if a:out.append((turn,a))
            if a=='submit':break
        return tuple(out)
    d={'xy':seq(0,0),'id':seq(1,1),'stop':seq(0,1),'move':seq(1,0)}
    for name,k in [('xy',0),('id',1)]:
        for turn in diff:
            v=seq(k,k,turn)
            if v!=d[name]:d[f'{name}-{turn}']=v
    return d

def tasks():
    past=read(SOURCE)
    for tag,r,old,known,extras in records():
        for i,s in enumerate(extras):
            entry=past[f"{tag}-{r['cell']:02d}-{i:02d}"]
            assert tuple(events(entry))==s
            known[s]=entry
        p=plans(r)
        assert tuple(events(old['point']))==p['xy'] and tuple(events(old['label']))==p['id']
        extra=[v for v in dict.fromkeys(p.values()) if v and v[-1][1]=='submit' and v not in known]
        yield f"{tag}-{r['cell']:02d}",r,known,p,extra

if __name__=='__main__':
    todo=[(f'{k}-{i:02d}',r,seq) for k,r,_,_,extras in tasks() for i,seq in enumerate(extras)]
    print('new simulations',len(todo),Counter((r['task'],r['method']) for _,r,_ in todo),flush=True)
    if len(sys.argv)==1:sys.exit()
    base=Path(sys.argv[1]).resolve()
    base.mkdir(parents=True,exist_ok=True)
    for i,(name,r,seq) in enumerate(todo):
        if (base.parent/'STOP').exists():break
        dest=base/(name+'.json')
        if dest.exists():continue
        print('start',i,name,flush=True)
        v=replay(r,seq)
        dest.with_suffix('.tmp').write_text(json.dumps(v)+'\n')
        dest.with_suffix('.tmp').replace(dest)
        print('end',i,v.get('abort','ok'),v['success'],flush=True)
        gc.collect()

