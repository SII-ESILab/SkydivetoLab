"""Can two reference readings identify a stale result from visible pixels alone?"""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys
from verify_eds_grid import data,read
import verify_eds_retarget as previous

out=data/'eds-reference-20261220.json'
crops={1280:(118,502,410,746),1024:(40,482,310,706),1440:(130,546,454,821)}
pairs=[(k+1,k+j,0) for k in (0,6,12) for j in (5,6,4,1)]
old={(r['block'],r['site']):r for r in read(data/'eds-identity-20261220.json')}
grid=previous.parents['grid']

def classify(views):
    (a,x),(b,y)=views
    if a==b:return 'unknown'
    if x==y:return 'valid'
    if a==x and b==y:return 'stale'
    return 'unknown'

def extract(A,B):
    from PIL import Image, ImageChops
    rows=previous.extract('restore',B,pairs)
    for r in rows:
        b,i=r['block'],r['site']
        w=grid['points'][r['second']-1]['width']
        fs=[d/'runs'/f'{b}-{i}-1-{stage}.png' for d in (A,B) for stage in ('first','second')]
        assert sha256(fs[1].read_bytes()).hexdigest()==old[b,i]['viewport_sha256']
        ims=[Image.open(f).convert('RGB').crop(crops[w]) for f in fs]
        hashes=[sha256(im.tobytes()).hexdigest() for im in ims]
        def different(i,j):
            diff=ImageChops.difference(ims[i],ims[j])
            return sum(n for n,p in diff.getcolors(diff.width*diff.height) if any(p))
        r.update(width=w,crop=list(crops[w]),hashes=[hashes[:2],hashes[2:]],
                 pixels=[different(u,v) for u,v in [(0,1),(2,3),(0,2),(1,3)]],
                 reference=old[b,i]['sha256'])
    return rows

def audit(rows,partial=False):
    keys={(r['block'],r['site']) for r in rows}
    assert len(keys)==len(rows)==len({r['sha256'] for r in rows})
    assert keys<=set(old) and (partial or keys==set(old))
    refs={(r['block'],r['site']):r for r in grid['controls']}
    results=defaultdict(Counter)
    for r in rows:
        b,i=r['block'],r['site']
        p=old[b,i]
        u,v,t=pairs[i-1]
        first,last=refs[b,u],refs[b,v]
        assert [r['first'],r['second'],r['pause']]==[u,v,t]
        assert p['second']==v and p['sha256']==r['reference']!=r['sha256']
        assert p['screen']==r['screen']==first['screen']==last['screen']
        assert r['width']==grid['points'][v-1]['width'] and tuple(r['crop'])==crops[r['width']]
        assert r['shift']==[0,0] and r['presses'][1]==p['presses'][1]
        assert r['clicks']==first['clicks']+['close-area','map-div']+last['clicks']
        for event,ref in zip(r['presses'],(first,last)):
            assert event==dict(press=ref['press'],pixel=ref['rgb_xy'],color=ref['color'],target=ref['down'])
        assert r['results'][0]['name']!=p['results'][0]['name']
        for result,ref in zip(r['results'],[first,last if last['curve'] else first]):
            assert all(result[k]==ref[k] for k in ['curve_hash','name','size'])
        (a,x),(c,y)=r['hashes']
        assert all((n==0)==(s==z) for n,(s,z) in zip(r['pixels'],[(a,x),(c,y),(a,c),(x,y)]))
        target='valid' if last['curve'] else 'stale'
        predictions={'workflow':'valid' if len(r['passed'])==4 else 'stale',
                     'A':'stale' if a==x else 'valid','B':'stale' if c==y else 'valid','two':classify(r['hashes'])}
        for rule,pred in predictions.items():results[rule][target,pred]+=1
        if predictions['two']!=target:print('disagreement',b,i,r['pixels'],target,predictions['two'])
    for rule,cm in results.items():
        print(rule,sum(n for (a,b),n in cm.items() if a==b),'of',len(rows),dict(cm))

if __name__=='__main__':
    if len(sys.argv)==1:audit(read(out))
    else:
        rows=extract(Path(sys.argv[1]),Path(sys.argv[2]))
        audit(rows,'--partial' in sys.argv)
        if '--partial' not in sys.argv:out.write_text(json.dumps(rows,indent=1)+'\n')
