"""Verify a paired probe of Release and Withdraw in ten scenes."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from replay_subsets import events, tasks
from verify_subsets import FILE, DATA, load_simulations

SEEDS = (211,212,*range(1601,1609))
OUTPUT = DATA/'withdrawal-20261220.json'


def schedules():
    new = json.loads(FILE.read_bytes())['simulations']
    for key, row, cache, plans, extra in tasks():
        if key == 'robots-09':
            break
    assert key=='robots-09' and row['seed']==211
    for n,seq in enumerate(extra):
        rec = new[f'{key}-{n:02d}']
        assert tuple(events(rec))==seq
        cache[seq] = rec
    out = {}
    for tag in ('00','01','10','11'):
        edits = tuple(sorted([2,3,4,5,8]+[k for k,b in zip((6,7),tag) if b=='1']))
        seq = plans[edits]
        assert len(seq)==8 and seq[5][1]==('release_tube' if tag[0]=='1' else 'approach_tube')
        assert seq[6][1]==('withdraw' if tag[1]=='1' else 'release_tube')
        out[tag] = (seq,row,cache[seq])
    return out


def check(data):
    refs = schedules()
    assert set(data)=={f'{seed}-{tag}' for seed in SEEDS for tag in refs}
    totals, states, rise = Counter(), {}, defaultdict(list)
    for key, r in data.items():
        seed, tag = r['seed'],key[-2:]
        seq, row, ref = refs[tag]
        assert key==f'{seed}-{tag}' and r['choices']==list(map(int,tag))
        assert r['source_sha256']==row['source_sha256']
        log = r['events']
        skills = [v for _,v in seq]+['hold']
        assert [e['skill'] for e in log]==skills
        for t,e in enumerate(log):
            assert e['check']==e['predicate'] and e['resets']==0 and e['error'] is None
            assert abs(e['steps']*.002-e['sim_s'])<.0002 and e['submitted']==(t>=7)
            assert e['pads']==sum('pad' in s for s in e['cap_contacts'])
            state_key=(seed,tuple(skills[:t+1]))
            assert states.setdefault(state_key,e['state_sha256'])==e['state_sha256']
            if seed==211 and t<8:
                orig=ref['events'][t]
                assert e['sim_s']==orig['sim_s'] and e['predicate']==orig['passed']
        before, end, submit, later = log[-4:]
        assert submit['state_sha256']==end['state_sha256']
        assert later['steps']==end['steps']+500 and submit['steps']==end['steps']
        assert submit['predicate']==later['predicate']==end['predicate']
        totals[(tag,submit['predicate'],submit['pads'])]+=1
        rise[tag].append(submit['height']-before['height'])
    print('Runs by choice, pass and touching pads',totals)
    print('Height change on turn 7 in mm',{k:(min(v),max(v)) for k,v in rise.items()})
    return totals


if __name__=='__main__':
    if len(sys.argv)>1:
        data=load_simulations(Path(sys.argv[1]))
        check(data)
        OUTPUT.write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        check(json.loads(OUTPUT.read_bytes()))
