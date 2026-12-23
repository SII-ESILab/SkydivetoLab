"""Compare the visible result of two EDS measurements to single-click controls."""
from collections import defaultdict
from pathlib import Path
from hashlib import sha256
import sys,json
import verify_eds_retarget as prior
from verify_eds_grid import data,read
out=data/'eds-identity-20261220.json'
pairs=[(k+5,k+j,0) for k in [0,6,12] for j in [5,6,4,1]]
def extract(folder):
    from PIL import Image, ImageChops
    def frame(block,i):return folder/'runs'/f'{block}-{i}-1-second.png'
    rows=prior.extract('restore',folder,pairs)
    for r in rows:
        b,i=r['block'],r['site']
        f=frame(b,i)
        r['viewport_sha256']=sha256(f.read_bytes()).hexdigest()
        rgb=lambda file:Image.open(file).convert('RGB')
        diff=ImageChops.difference(rgb(frame(b,i-(i-1)%4)),rgb(f))
        r['pixels_changed']=sum(n for n,p in diff.getcolors(diff.width*diff.height) if any(p))
        r['bbox']=list(diff.getbbox() or ())
    return rows

def audit(rows):
    parent=prior.parents['grid']
    refs={(r['block'],r['site']):r for r in parent['controls']}
    assert len(rows)==len({r['sha256'] for r in rows})==24
    by={(r['block'],r['site']):r for r in rows}
    labels=defaultdict(set)
    for b in (1,2):
        for i,(a,c,_) in enumerate(pairs,1):
            r=by[b,i]
            start,end=refs[b,a],refs[b,c]
            assert (a,c,0)==(r['first'],r['second'],r['pause']) and r['shift']==[0,0]
            assert r['screen']==start['screen']==end['screen']
            assert r['passed']==['S1','S2','S3','S4']
            assert r['clicks']==start['clicks']+['close-area','map-div']+end['clicks']
            for event,ref in zip(r['presses'],(start,end)):
                assert event==dict(target=ref['down'],press=ref['press'],color=ref['color'],pixel=ref['rgb_xy'])
            assert start['name']=='6' and end['name']==['6','6','undefined','7' if 5<=i<=8 else '13'][(i-1)%4]
            assert len(r['results'])==2
            for v,ref in zip(r['results'],(start,end if end['curve'] else start)):
                assert all(v[k]==ref[k] for k in ('curve_hash','name','size'))
                labels[v['name']].add(v['labels_sha256'])
            assert (r['results'][0]==r['results'][1])==(i%4!=0)
            base=by[b,i-(i-1)%4]
            assert (r['pixels_changed']==0)==(r['viewport_sha256']==base['viewport_sha256'])==(not r['bbox'])
            if i%4==0:
                print('block',b,'width',parent['points'][a-1]['width'],'changed pixels',
                      [by[b,k]['pixels_changed'] for k in range(i-3,i+1)])
    assert all(len(v)==1 for v in labels.values()) and len(set.union(*labels.values()))==3

if __name__=='__main__':
    rows=extract(Path(sys.argv[1])) if len(sys.argv)>1 else read(out)
    audit(rows)
    if len(sys.argv)>1:out.write_text(json.dumps(rows,indent=1)+'\n')
