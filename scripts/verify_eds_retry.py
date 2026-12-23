"""Verify matched Point replays and the original screen coordinates."""
from pathlib import Path
import hashlib,json,sys
from collections import Counter

root=Path(__file__).resolve().parents[1]/'dist/research'
file=root/'eds-retry-20261220.json'
prior={r['cell']:r for r in json.loads((root/'screen-20261220/api-paired.json').read_text())['attempts']}
turns={26:(19,21,22,23,24),32:(18,28,24,29,30)}
def original(cell,turn):
    t=prior[cell]['turns'][turn-1]
    assert t['turn']==turn
    return t

def at(cell,turn):
    t=original(cell,turn)
    assert t['action']=='click'
    return [round(t['params'][k]*n/1000) for k,n in zip('xy',(1279,899))]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def extract(folder):
    from PIL import Image
    out=[]
    for f in sorted(folder.glob('*.json')):
        d=json.loads(f.read_text())
        assert not d['err']
        r={k:d[k] for k in ('cell','arm','block','xy','step','press','passed','sha256','obs')}
        for key,stage in zip(('prep','ready','modal','open','moved','after'),('sample','ready','modal','open','shift','end')):
            assert sha(f.with_name(f.stem+'-'+stage+'.png'))==d[key]['sha']
        r['before']=d['open']['sha']
        image=Image.open(f.with_name(f.stem+'-open.png')).convert('RGB')
        top=129 if d['cell']==26 else 315
        r['instrument']=hashlib.sha256(image.crop((33,top,1200,min(top+620,900))).tobytes()).hexdigest()
        y=233 if d['cell']==26 else 354
        r['spectrum']=hashlib.sha256(image.crop((220,y,666,y+242)).tobytes()).hexdigest()
        r['after']=d['after']['sha']
        r['actions']=d['after']['events']
        r['boundary']=len(d['open']['events'])
        r['enabled']=[d[k]['enabled'] for k in ('ready','modal','open','moved')]
        r['curve']=d['ready']['signature']
        assert d['ready']['curve']>2000 and all(d[k]['signature']==r['curve'] for k in ('modal','open','moved'))
        r['rects']=[d[k]['out']['btn-semiquant'] for k in ('open','moved')]
        out.append(r)
    return out

def verify(rows):
    assert len(rows)==len({r['sha256'] for r in rows})==16
    assert {(r['cell'],r['arm'],r['block']) for r in rows}=={(c,a,b) for c in turns for a in '0RST' for b in '12'}
    counts=Counter()
    for cell,(sample,miss,label,close,after) in turns.items():
        assert prior[cell]['task']=='eds-point' and prior[cell]['passed']==['S1','S2','S3']
        group=[r for r in rows if r['cell']==cell]
        assert len({(r['instrument'],r['spectrum'],r['curve']) for r in group})==1
        top=129 if cell==26 else 320
        for r in group:
            a=r['arm']
            x,y=at(cell,miss)
            assert r['xy']==[x,y+(0 if cell==26 else -5)]
            assert r['step']==(0 if a in '0R' else -88 if cell==26 else 88)
            assert r['enabled']==[False,True,True,True]
            b,m=r['rects']
            assert b['y']-m['y']==r['step'] and b['x']==m['x']
            assert b['x']<=x<b['x']+b['width'] and b['y']<=r['xy'][1]<b['y']+b['height']
            events=r['actions']
            assert all(e[4] for e in events)
            start=events[:r['boundary']]
            order=[sample,miss,label,close] if cell==26 else [sample,label,miss,close]
            targets=['micrograph-canvas','btn-semiquant','btn-label','close-area'] if cell==26 else ['micrograph-canvas','btn-label','modal-area','close-area']
            presses=[e for e in start if e[0]=='pointerdown']
            assert [e[1] for e in presses]==targets
            assert [[int(e[2])+33,int(e[3])+top] for e in presses]==[at(cell,i) for i in order]
            assert 'btn-semiquant' not in [e[1] for e in start if e[0]=='click']
            tail=events[r['boundary']:]
            expected=None if a=='0' else [x,r['xy'][1]-(r['step'] if a=='T' else 0)]
            assert r['press']==expected
            if expected:
                down,=[e for e in tail if e[0]=='pointerdown']
                assert [33+int(down[2]),top+(0 if cell==26 else -5)-r['step']+int(down[3])]==expected
            else:assert not tail
            if a=='S':assert down[1]==('buttons-div' if cell==26 else 'btn-elements')
            success=a in 'RT'
            assert ('btn-semiquant' in [e[1] for e in tail if e[0]=='click'])==success
            assert r['passed']==['S1','S2','S3']+(['S4'] if success else [])
            assert r['obs']==({'name':'7' if cell==26 else '13','size':[1652,678]} if success else {'name':'','size':None})
            counts[a]+=int(success)
    print('Table and full credit per four cases',dict(counts))

if __name__=='__main__':
    if len(sys.argv)==1:verify(json.loads(file.read_text()))
    else:
        rows=extract(Path(sys.argv[1]))
        verify(rows)
        Path(sys.argv[2]).write_text(json.dumps(rows,separators=(',',':'))+'\n')
