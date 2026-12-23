"""Audit the arena sensitivity runs and the timed recovery of the rack transfer."""
import hashlib
import json
import sys
from pathlib import Path

data = Path(__file__).resolve().parents[1]/'dist/research'
result = data/'late-lift-20261220.json'
seeds = range(1601,1609)
delays = (50,100,150,200,300)
read = lambda p: json.loads(p.read_text())
original = read(data/'transfer-scenes-20261220.json')
records = {(r['seed'],r['key']):r for r in original['records']}


def arena(rows):
    by_key = {(r['seed'],r['key'],r['mib']):r for r in rows}
    assert len(by_key) == len(rows) == 26
    for seed in [1601,1602,1603]:
        for key in [0,2,6,7]:
            ref = records[seed,key]
            a,b = [by_key[seed,key,n] for n in (64,128)]
            assert a.keys()==b.keys()
            assert all(a[k]==b[k] for k in a if k not in ('arena','mib'))
            for row in (a,b):
                assert row['arena']==row['mib']*1024**2
                assert not any(row['warnings']) and not row['after']['resets']
                assert row['after']['predicate']==row['events'][-1]['predicate']==(key in (2,7))
                assert row['after']['steps']==row['events'][-1]['steps']+500
            if 'abort' in ref:
                base = by_key[seed,key,0]
                assert base['arena']==15*1024**2 and not any(base['warnings'])
                assert all(base[k]==v for k,v in ref.items())
                assert ref['steps']==2335 and base['pre']==a['pre']
                assert a['events'][:len(ref['events'])]==ref['events']
                assert a['peak_arena']>base['arena']
                assert a['after']['peak_mm']>1000
                print('Recovered simulation',seed,key,a['peak_contacts'],a['peak_constraints'],a['after']['peak_mm'])
            else:
                assert all(a[k]==v for k,v in ref.items())
    assert by_key[1602,0,0]['pre']==by_key[1602,6,0]['pre']


def audit(rows,partial=False):
    seen = {}
    for r in rows:
        seed,kind,n = r['seed'],r['kind'],r['delay']
        ref = records[seed,2]
        ev = r['events']
        assert r['source_sha256']==ref['source_sha256'] and ev[:3]==ref['events'][:3]
        assert not any(r['warnings']) and not ev[-1]['resets'],(seed,kind,n)
        assert ev[3]['skill']=='prefix' and ev[3]['steps']==ev[2]['steps']+n
        assert 0<=r['source_contact_steps']<=n
        if kind=='direct':
            assert n==0 and ev[3]['state_sha256']==ev[2]['state_sha256']
            direct=[{k:v for k,v in e.items() if k!='frame'} for e in ev if e['skill']!='prefix']
            assert direct==ref['events']+[ref['after']]
        assert 'abort' not in r,(seed,kind,n,r.get('abort'))
        assert [e['skill'] for e in ev[4:]]==original['paths'][2][2:]+['hold']
        assert ev[-2]['submitted'] and ev[-1]['steps']==ev[-2]['steps']+500
        for e in ev[-2:]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        seen[seed,kind,n]=r
    wanted={(s,'direct',0) for s in seeds}|{(s,k,n) for s in seeds for k in ['move','wait'] for n in delays}
    assert len(seen)==len(rows) and set(seen)<=wanted
    if not partial:
        assert set(seen)==wanted
    for n in delays:
        pairs=[(seen[s,'move',n],seen[s,'wait',n]) for s in seeds
               if (s,'move',n) in seen and (s,'wait',n) in seen]
        if not pairs:continue
        assert all(a['events'][3]['steps']==b['events'][3]['steps'] for a,b in pairs)
        print(n*2,'ms',len(pairs),'pairs')
        for arm in zip(*pairs):
            print(arm[0]['kind'],'submit, hold',*[sum(a['events'][i]['predicate'] for a in arm) for i in [-2,-1]],
                  'gap >15 at cut',sum(a['events'][3]['separation']>15 for a in arm))
    print(len(rows),'recovery conditions verified')


if __name__=='__main__':
    if len(sys.argv)>1:
        a,b=map(Path,sys.argv[1:3])
        d={'arena':[read(f) for f in sorted(a.glob('runs/*.json'))],
           'recovery':[read(f) for f in sorted(b.glob('runs/*.json'))]}
        for row in d['recovery']:
            for ev in row['events']:
                if 'frame' in ev:
                    f=b/'frames'/f"{row['kind']}-{row['delay']}-{ev['skill']}.png"
                    assert hashlib.sha256(f.read_bytes()).hexdigest()==ev['frame']
        arena(d['arena'])
        audit(d['recovery'],'--partial' in sys.argv)
        if '--export' in sys.argv and '--partial' not in sys.argv:
            result.write_text(json.dumps(d,separators=(',',':'))+'\n')
    else:
        d=read(result)
        arena(d['arena'])
        audit(d['recovery'])
