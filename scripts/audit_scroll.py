"""Match a fixed EDS background patch and examine the last pre-restart action."""
from collections import Counter
from pathlib import Path
import json
import sys
from audit_restart import TRIALS, ROOT, FILE, digest

out = ROOT/'scroll-20261220.json'
base = json.loads(FILE.read_text())
trials = {r['cell']:r for r in TRIALS}
actions = {r['cell']:r['actions'] for r in base['traces']}
roi = (60,370,1190,770)
limit = 4520


def restarts():
    for cell,s in actions.items():
        for i,ch in enumerate(s):
            if ch!='S' or s[i+1:i+2] not in ('A','C','I','X'):
                continue
            j=i+1
            while j<len(s) and s[j] in 'IX':
                j+=1
            a=max(s.index('S'),s.rfind('A',0,i))
            assert a<i
            yield cell,a+1,i+1,s[j:j+1],trials[cell]['status']=='submitted' and j==s.rfind('A')


def plan():
    data=[]
    for c,start,end,answer,final in restarts():
        if not final:
            continue
        assert answer=='A'
        ops=[]
        for t in trials[c]['turns'][start:end]:
            p=t['params'].copy()
            if 'x' in p:
                for a,n in zip('xy',(1279,899)):
                    p[a]=round(p[a]*n/1000)
            ops.append(dict(turn=t['turn'],act=t['action'],params=p,sha=t['frame_sha256']))
        data.append(dict(cell=c,task=trials[c]['task'],ops=ops))
    return data


def collect(paired,folder):
    from PIL import Image,ImageChops
    def archived(c,i):
        r=trials[c]
        f=paired/f"{c:02d}"/r['attempt_id']/f"frame-{i-1:03d}.png"
        assert digest(f.read_bytes())==r['turns'][i-1]['frame_sha256']
        with Image.open(f) as im:
            return im.convert('L')
    ref=archived(9,8)
    def delta(a,b=ref):
        return sum(ImageChops.difference(a.crop(roi),b.crop(roi)).histogram()[4:])
    rows=[]
    for c,r in trials.items():
        if r['task'].startswith('eds-'):
            rows.append(dict(cell=c,frames=next(v['frames'] for v in base['traces'] if v['cell']==c),
                             differences=[delta(archived(c,t['turn'])) for t in r['turns']]))
    controls=[]
    for f in sorted(folder.glob('[12]-*-[BUNW].json')):
        raw=json.loads(f.read_text())
        cell=raw['cell']
        rec={k:raw[k] for k in ('cell','block','arm','sha256','passed','exit') if k in raw}
        rec['slider_warning']=bool(raw['errors'])
        assert all('slider prior to initialization' in e for e in raw['errors'])
        rec['targets']=raw.get('targets',[])
        rec['steps']=[]
        for tag in raw['history']:
            path=f.parent/(f.stem+'-'+str(tag))
            dom=json.loads(path.with_suffix('.json').read_text())
            doc=dom['inner']
            img=path.with_suffix('.png')
            with Image.open(img) as screen:
                g=screen.convert('L')
            item=dict(turn=tag,document=doc['y'],body=doc['top'],panel=doc.get('panel'),
                      hits=sum(int(q[-1]) for q in doc['sample']),
                      targets=dict(Counter(q[3] for q in doc['sample'])),presses=doc['press'],
                      difference=delta(g),image=digest(img.read_bytes()))
            if isinstance(tag,int):
                a=archived(cell,tag)
                # The local frame begins five pixels higher on the page.
                item['aligned']=delta(g,a.transform(a.size,Image.Transform.AFFINE,(1,0,0,0,1,5)))
            rec['steps'].append(item)
        controls.append(rec)
    return dict(rows=rows,controls=controls)


def check(data):
    gray=set()
    starts=set()
    split=Counter()
    by_model=Counter()
    calls=[]
    assert [r['cell'] for r in data['rows']]==[c for c,r in trials.items() if r['task'].startswith('eds-')]
    for r in data['rows']:
        c=r['cell']
        ts=trials[c]['turns']
        assert r['frames']==digest(''.join(t['frame_sha256'] for t in ts).encode())
        assert len(ts)==len(r['differences'])
        for t,n in zip(ts,r['differences']):
            assert 0<=n<=442 or 23502<=n<=452000
            if n>=limit:
                continue
            i=t['turn']
            gray.add((c,i))
            if (c,i-1) not in gray:
                starts.add((c,i))
            split[t['action'],t['params'].get('direction')]+=1
            by_model[trials[c]['model']]+=1
            calls.append(t)
    assert (len(gray),len(starts),len({c for c,i in gray}))==(50,20,11)
    assert sum(len(r['differences']) for r in data['rows'])==695
    print('Gray frames',len(gray),'segments',len(starts),split,by_model)
    print('Reported tokens',sum(t['tokens'] for t in calls),'request s',round(sum(t['latency_s'] for t in calls),3))
    gaps=Counter()
    clicked=0
    for c,start,end,answer,final in restarts():
        gaps[end-start==1,answer]+=1
        if end>start+1:
            ts=trials[c]['turns'][start:end-1]
            clicked+=any(t['action']=='click' and 33<=round(t['params']['x']*1279/1000)<1231
                         and (320 if trials[c]['task']=='eds-point' else 343)<=round(t['params']['y']*899/1000)<900
                         for t in ts)
    assert clicked==53
    print('Immediate / later',gaps)
    assert sum(gaps.values())==134 and sum(n for (im,a),n in gaps.items() if im)==76
    assert sum((c,i) in gray for c,s,i,a,f in restarts())==6
    assert sum(trials[c]['task']=='eds-point' for c,i in gray)==43
    arms={v['cell']:v['ops'][-1]['turn'] for v in plan()}
    assert arms=={8:6,9:8,10:13,12:8,32:15}
    controls=data['controls']
    assert sorted((r['cell'],r['block'],r['arm']) for r in controls)==[
        (c,b,a) for c in sorted(arms) for b in '12' for a in ('BNUW' if c in (9,32) else 'B')]
    records=set()
    for r in controls:
        c,a=r['cell'],r['arm']
        steps=r['steps']
        last=steps[-1]
        if 'exit' in r:
            assert c==32 and a=='N' and r['exit']==10 and r['targets'][-1]==[9,'myscope-logo']
            continue
        records.add(r['sha256'])
        assert all(p[-1] for p in last['presses'])
        assert last['turn']==dict(U='reverse',W='hold').get(a,arms[c])
        print(c,r['block'],a,r['passed'],last['hits'],last['difference'],last.get('aligned'),r['slider_warning'])
        if c not in (9,32):
            continue
        if a in ('B','U','W'):
            pre=steps[-2] if a in ('U','W') else last
            assert pre['document']==681 and pre['panel'][1]<0 and pre['hits']==0
            assert pre['difference']<limit and pre['aligned']<limit
            assert pre['presses'][-1][1]==('close-area' if c==9 else '')
            assert r['passed']==([] if c==9 else ['S1'])
        if a in ('U','N'):
            assert last['document']==0 and last['panel'][1]>500
            assert last['difference']>limit
            if c==32:
                assert last['targets'].get('micrograph-canvas')==20
            elif a=='U':
                assert last['targets'].get('elements-div',0)>0
        if a=='W':
            if c==32:
                assert last['document']==681 and last['difference']<limit and last['hits']==0
            else:
                assert last['document']==55 and last['difference']>limit
                assert last['targets'].get('elements-div',0)>0
            print('Wait',c,last['document'],last['targets'])
    assert len(records)==20
    print('22 branches, 20 distinct record hashes')


if __name__=='__main__':
    if len(sys.argv)==2:
        Path(sys.argv[1]).write_text(json.dumps(plan(),indent=1))
    elif len(sys.argv)==4:
        study=collect(Path(sys.argv[1]),Path(sys.argv[2]))
        check(study)
        Path(sys.argv[3]).write_text(json.dumps(study,separators=(',',':'))+'\n')
    else:
        check(json.loads(out.read_text()))
