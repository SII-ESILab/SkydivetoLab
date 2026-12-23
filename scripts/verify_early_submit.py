"""Compare position credit to gripper contact and a post-score withdrawal probe."""
from pathlib import Path
from collections import Counter
import sys
import json
from verify_subsets import load_simulations, DATA

OUTPUT = DATA / 'early-submit-20261220.json'
ARMS = ('early','wait','release')
PREFIX = ['approach_tube','grip_tube','lift_tube','transfer_tube','lower_tube']


def verify(data, partial=False):
    expected = {f'{n}-{a}' for n in range(1701,1713) for a in ARMS}
    assert data.keys() <= expected
    if not partial:
        assert data.keys()==expected
    seen, stats = {}, {a:Counter() for a in ARMS}
    for key,r in data.items():
        seed,arm = r['seed'],r['arm']
        assert key==f'{seed}-{arm}' and r['source_sha256']=='cb29295dda8f3190008e4d595c4d7fe4cc7a115ca64ecf025f31e3183721a163'
        log = r['events']
        middle = {'early':[], 'wait':['wait'], 'release':['release_tube']}[arm]
        assert [e['skill'] for e in log]==PREFIX+middle+['submit','hold','probe']
        assert seen.setdefault(seed,log[:5])==log[:5]
        for i,e in enumerate(log):
            assert e['error'] is None and e['resets']==0 and e['predicate']==e['check']
            assert e['submitted']==(i>=len(log)-3)
            assert abs(e['steps']*.002-e['sim_s']) < .0002
            assert e['pads']==sum('pad' in contact for contact in e['cap_contacts'])
        s,h,x = log[-3:]
        assert s['state_sha256']==log[-4]['state_sha256']
        assert h['steps']==s['steps']+500
        assert s['steps']==log[4]['steps']+(0 if arm=='early' else 200)
        assert 98<x['tool_z']-h['tool_z']<102
        assert s['tool_command']==h['tool_command']==x['tool_command']==(0 if arm=='release' else 240)
        d=stats[arm]
        d['n']+=1
        d['credit']+=s['predicate']
        d['touch']+=s['pads']==2
        d['after_hold']+=h['predicate']
        d['after_probe']+=x['predicate']
        d['carried']+=x['height']-h['height']>50
        d['credit_touch_carried']+=s['predicate'] and s['pads']==2 and x['height']-h['height']>50
    for arm in ARMS:
        print(arm,dict(stats[arm]))
    return stats


if __name__=='__main__':
    if len(sys.argv)>1:
        records=load_simulations(Path(sys.argv[1]))
        partial='--partial' in sys.argv
        verify(records,partial)
        if not partial:
            OUTPUT.write_text(json.dumps(records,separators=(',',':'))+'\n')
    else:
        verify(json.loads(OUTPUT.read_bytes()))
