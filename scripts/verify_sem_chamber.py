"""Check that chamber flags, visible click labels and final scores refer to the same events."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
from export_sem_chamber import inventory
ROOT=Path(__file__).resolve().parents[1]
def verify(d):
    assert d['history']==inventory(ROOT/'dist/records')
    assert len(d['history'])==12
    print('Archived S3, open at last logged save:',Counter((v['s3'],v['events'][-1][2]) for v in d['history']))
    for p in d['plans']:
        assert p['digest']==sha256(p['text'].encode()).hexdigest()
    for name,arms,n in [('trials',['early','single','wait'],2),('repeat',['early','late'],3),
                        ('full',['early','wait','retry','voltage'],2)]:
        group=[r for r in d['runs'] if r['study']==name]
        assert sorted((r['arm'],r['block']) for r in group)==[(a,b) for a in sorted(arms) for b in range(1,n+1)]
        for r in group:
            arm=r['arm']
            t={v['label']:v for v in r['states']}
            end=t['end']
            assert abs(end['ms']-(12000 if name=='trials' else 14000))<200
            assert t['opened']['open'] and t['opened']['text']=='OPEN'
            assert t['before']['enabled']
            assert t['before']['placed']==(arm in ('wait','voltage'))
            assert end['placed']
            retried=(arm=='retry' or (name=='repeat' and arm=='early'))
            if name!='trials':
                assert t['retry']['text']=='CLOSE'
                if name=='repeat':
                    assert not t['retry']['open'] and t['retry']['enabled']==retried
                    assert (t['after']['events'][-1][2]<5000)==retried
            assert all(0<=v['ms']<=end['ms'] for v in r['states'][1:])
            assert end['open']==(arm=='single' or retried)
            assert ('S3' in end['credit'])==(arm in ('wait','voltage') or retried)
            for v in r['states']:
                assert v['events']==end['events'][:len(v['events'])]
                assert set(v['credit'])=={a for a,b,ms in v['events']}
                assert v['open']==(len(v['events'])%2==0)
                assert all({'OPEN':'S2','CLOSE':'S3','VENT':'S1'}[b]==a for a,b,ms in v['events'])
            if name=='full':
                assert r['sequence'][:len(end['events'])]==[v[:2] for v in end['events']]
                assert r['save']==dict(chamber_open=end['open'],sample_placed=True,ht_on=True,last_scan_mode='scan1')
                assert r['success']==(len(r['passed'])==11)
                assert r['success']==('S3' in end['credit'])
                assert ['S5','WOOD'] in r['sequence']
                assert ['S7','value: '+('2' if arm=='voltage' else '1')] in r['sequence']
                assert len(r['png_sha256'])==64 and r['png_bytes']>1000
        print(name,'arm, S3, open:',Counter((v['arm'],'S3' in v['states'][-1]['credit'],v['states'][-1]['open']) for v in group))
    print('Submissions:',Counter((v['arm'],v['success']) for v in group))
if __name__=='__main__':
    verify(json.loads((ROOT/'dist/research/sem-chamber-20261220.json').read_text()))

