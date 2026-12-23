"""Check fixed-offset dispatches and margins on recorded robot button predictions."""
import io
import json
import sys
from pathlib import Path
from contextlib import redirect_stdout
from collections import Counter
import verify_feedback as feedback
from replay_point_offsets import jobs, variants, events
from verify_coordinates import read,ROOT
from verify_decoder_transfer import screen_rows
FILE=ROOT/'point-offsets-20261220.json'
RADII=[0,1,2,4,8]


def margin(box,x,y):
    left,top,right,bottom=box
    return min(x-left,right-x,y-top,bottom-y)


def grid(x,y):
    return round(x*1023/1000),round(y*639/1000)


def retry_panel():
    data=read(ROOT/'feedback-20261220.json')
    with redirect_stdout(io.StringIO()):
        feedback.verify(data)
        refs,keys,_=feedback.frames()
        sets={s:feedback.fixed(s,data,refs,keys) for s in ['cross','cap','transfer']}
    rows=[]
    for model in sorted(data['settings'])+['first']:
        for k in sorted(keys):
            group=sets[k[0]][feedback.DS,k] if model=='first' else sets['cross'][model,k]
            for arm in ['retry','hit']:
                r=group[arm]
                box=refs[k][0]['layout'][r['target']][1]
                m=margin(box,*grid(*r['xy']))
                assert (m>=0)==(r['hit']==r['target'])
                rows.append(dict(model=model,key=list(k),arm=arm,margin=m,fenced=r['fenced']))
    assert len(rows)==96
    return rows


def location_panel():
    # Named rows and the additional DeepSeek grid repetitions cross cameras and menus.
    reference=screen_rows()
    index={(r['group'],r['cell']):r for r in reference}
    folder=ROOT/'coordinates-20261220'
    screens=read(folder/'screens.json')
    trials=screens['rows']
    rows=[]
    for group,raw in [('named',trials),('repeat',read(folder/'repeats.json')['rows'])]:
        for r in raw:
            source=r if group=='named' else trials[r['source']]
            if source['units']!='normalized':continue
            key=group,r['cell']
            layout=screens['layouts'][source['task']+str(source['menu'])]
            a=r['answer']
            m=margin(layout[source['target']][1],*grid(a['x'],a['y'])) if a else None
            ref=index[key]
            assert (m is not None and m>=0)==bool(ref['hits'][0])
            rows.append(dict({k:ref[k] for k in ('group','cell','model','scene','menu','skill')},margin=m))
    assert len(rows)==112
    return rows


def index_cases(row,choices):
    zero=tuple(events(row))
    assert (0,0) in choices[zero]
    return [zero]+[k for k in choices if k!=zero]


def trace_study(new):
    results=[]
    seen=set()
    for job in jobs():
        tag,row,_,old=job
        choices,extra=variants(job)
        prior={tuple(events(rec)):rec for rec in old.values()}
        order=index_cases(old['point'],choices)
        ids=[None]*289
        outcomes=[]
        for n,seq in enumerate(order):
            if seq in prior:
                rec=prior[seq]
            else:
                key=f"{tag}-{row['cell']:02d}-{extra.index(seq):02d}"
                rec=new[key]
                seen.add(key)
                assert tuple(events(rec))==seq
                if 'abort' in rec:
                    assert rec['abort']=='ik_unreachable' and rec['success'] is None
                else:
                    submitted=bool(seq and seq[-1][1]=='submit')
                    assert rec['submitted']==submitted
                    assert rec['success']==(submitted and rec['events'][-1]['passed'])
            outcomes.append(rec['success'])
            for x,y in choices[seq]:
                j=17*(y+8)+x+8
                assert ids[j] is None
                ids[j]=n
        assert ids[144]==0 and None not in ids
        assert all(len(set(ids[j:j+17]))==1 for j in range(0,289,17))
        results.append(dict(source=tag,cell=row['cell'],model=row['model'],task=row['task'],seed=row['seed'],
                            origin=row['method'],ids=ids,outcomes=outcomes))
    assert len(seen)==len(new)==84 and len(results)==72
    return results


def tally(traces,radius,axis='both'):
    idx=[i for i in range(289) if max(abs(i%17-8),abs(i//17-8))<=radius
         and (axis!='x' or i//17==8) and (axis!='y' or i%17==8)]
    counts=Counter()
    for row in traces:
        scores=row['outcomes']
        seqs={row['ids'][i] for i in idx}
        values={scores[i] for i in seqs}
        counts['change']+=len(seqs)>1
        counts['unknown']+=None in values
        counts['lost']+=scores[0] and False in values
        counts['gain']+=not scores[0] and True in values
        counts['robust']+=values=={True}
    return dict(counts)


def build(raw):
    return dict(simulations=raw,traces=trace_study(raw),retries=retry_panel(),locations=location_panel())


if __name__=='__main__':
    if len(sys.argv)>1:
        data=build({f.stem:read(f) for f in sorted(Path(sys.argv[1]).glob('*.json'))})
        if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        data=read(FILE)
        assert data==build(data['simulations'])
    rows=data['traces']
    assert sum(len(r['outcomes']) for r in rows)==167
    for radius,changed in zip(RADII,[0,14,18,25,28]):
        lost=int(radius>=4)
        assert tally(rows,radius)==dict(change=changed,lost=lost,gain=0,unknown=0,robust=22-lost)
    example=next(r for r in rows if (r['source'],r['cell'])==('robots',3))
    for dy in range(-8,9):
        assert example['outcomes'][example['ids'][144+dy*17]]==(abs(dy)<=3)
    for radius in RADII:
        for axis in ['both','x','y']:
            print(radius,axis,tally(data['traces'],radius,axis))
    print('84 additional schedules and 72 × 289 fixed offsets checked')
