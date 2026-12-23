"""Separate EDS freshness from correct identification at two selected boundaries."""
from pathlib import Path
import json,sys
from collections import Counter
from hashlib import sha256
import verify_eds_retarget as previous
from verify_eds_reference import classify,crops
from verify_eds_grid import data,read

path=data/'eds-specificity-20261220.json'
pairs=[(i,j,0) for j in range(1,9) for i in [5,1]]
def extract(folder):
    from PIL import Image,ImageChops
    rows=previous.extract('restore',folder,pairs)
    cases=[]
    for b in [1,2]:
        by={r['site']:r for r in rows if r['block']==b}
        for j in range(1,9):
            sites=[2*j-1,2*j]
            if not all(k in by for k in sites):continue
            files=[folder/'runs'/f'{b}-{k}-1-{tag}.png' for k in sites for tag in ['first','second']]
            ims=[Image.open(f).convert('RGB').crop(crops[1280]) for f in files]
            hashes=[sha256(im.tobytes()).hexdigest() for im in ims]
            def diff(i,j):
                d=ImageChops.difference(ims[i],ims[j])
                return sum(n for n,p in d.getcolors(d.width*d.height) if any(p))
            cases.append(dict(block=b,site=j,runs=[by[k] for k in sites],crop=crops[1280],
                         hashes=[hashes[:2],hashes[2:]],pixels=[diff(i,j) for i,j in [(0,1),(2,3),(0,2),(1,3)]]))
    return cases

def audit(cases,partial=False):
    a,c=[{(r['block'],r['site']):r for r in d['controls']} for d in [previous.parents['grid'],previous.parents['near']]]
    ids={(r['block'],r['site']) for r in cases}
    assert len(ids)==len(cases) and ids<={(b,i) for b in (1,2) for i in range(1,9)}
    assert len({r['sha256'] for v in cases for r in v['runs']})==2*len(ids)
    assert partial or len(cases)==16
    stats=Counter()
    for v in cases:
        b,i=v['block'],v['site']
        original=c[b,1 if i<=4 else 5]['name']
        single=c[b,i]
        assert len(v['runs'])==2 and tuple(v['crop'])==crops[1280]
        for k,r in enumerate(v['runs']):
            first=a[b,[5,1][k]]
            assert r['block']==b and r['site']==2*i-1+k
            assert (r['first'],r['second'],r['pause'])==pairs[r['site']-1]
            assert r['screen']==first['screen']==single['screen'] and r['shift']==[0,0]
            assert r['clicks']==first['clicks']+['close-area','map-div']+single['clicks']
            assert r['passed']==['S1','S2','S3','S4']
            for press,ref in zip(r['presses'],[first,single]):
                assert press==dict(target=ref['down'],press=ref['press'],color=ref['color'],pixel=ref['rgb_xy'])
            for result,ref in zip(r['results'],[first,single if single['curve'] else first]):
                assert all(result[t]==ref[t] for t in ['name','curve_hash','size'])
        (u,x),(w,y)=v['hashes']
        assert u!=w and all((n==0)==(f==g) for n,(f,g) in zip(v['pixels'],[(u,x),(w,y),(u,w),(x,y)]))
        detected=classify(v['hashes'])
        truth='stale' if not single['curve'] else 'correct' if single['name']==original else 'wrong'
        stats[truth,detected]+=1
        print('block',b,'point',i,truth,detected,'target',original,'isolated',single['name'])
    print('Comparisons',len(cases),dict(stats))

if __name__=='__main__':
    if len(sys.argv)==1:audit(read(path))
    else:
        cases=extract(Path(sys.argv[1]))
        audit(cases,'--partial' in sys.argv)
        if '--export' in sys.argv:
            assert '--partial' not in sys.argv
            path.write_text(json.dumps(cases,indent=1)+'\n')
