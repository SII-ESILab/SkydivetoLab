"""Run archived robot responses through three dispatch rules in fresh AutoBio labs."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'dist/research/screen-20261220'
MODES = ('point', 'gap', 'label')


def actions(row, mode):
    """Yield the recorded response's action until submit or end of responses."""
    for t in row['turns']:
        button = t['label'] if mode=='label' else t['hit']
        if mode=='gap' and t['label'] and not button:
            x = round(t['x']*1023/1000)
            y = round(t['y']*639/1000)
            # Half of the eight-pixel gap goes to each adjacent button.
            last = len(row['layout'])-1
            if 711<=x<=1007 and 40<=y<=97+66*last:
                button = chr(65+(y-36)//66)
        skill = row['layout'][button][0] if button else None
        yield skill
        if skill=='submit':
            break


def simulate(row, skills):
    import autobio_transfer
    import autobio_unscrew
    cls = autobio_transfer.TransferLab if row['task']=='transfer' else autobio_unscrew.UnscrewLab
    cwd = Path.cwd()
    lab = cls(ROOT/'.local/autobio/autobio',row['seed'])
    try:
        assert lab.source_hash==row['source_sha256']
        assert not lab.state()['native_success']
        events = []
        for i,skill in enumerate(skills,1):
            if not skill:
                continue
            error = None
            try:
                lab.action(skill)
            except (ValueError,AttributeError,TypeError) as e:
                error = type(e).__name__
            state = lab.state()
            events.append(dict(turn=i,skill=skill,error=error,sim_s=state['sim_s'],
                               passed=state['native_success']))
        return dict(events=events,submitted=lab.sealed,
                    success=bool(lab.sealed and lab.state()['native_success']))
    finally:
        lab.close()
        os.chdir(cwd)


def work(job):
    tag, row, dest = job
    path = dest/f"{tag}-{row['cell']:02d}.json"
    by_actions = {}
    results = {}
    for mode in MODES:
        seq = tuple(actions(row,mode))
        if seq not in by_actions:
            by_actions[seq] = simulate(row,seq)
            import gc
            gc.collect()
        results[mode] = by_actions[seq]
    current = results[row['method']]
    observed = [{k:a[k] for k in ('skill','sim_s','passed')} for a in current['events'] if not a['error']]
    matches = (observed==row['executed'] and current['submitted']==(row['status']=='submitted')
               and current['success']==row['success'])
    path.write_text(json.dumps(dict(source=tag,cell=row['cell'],results=results,match=matches,
                                     simulations=len(by_actions)),indent=2)+'\n')
    return (path.stem,len(by_actions),matches)


def main():
    import multiprocessing
    import mujoco
    dest = Path(sys.argv[1]).resolve()
    dest.mkdir(exist_ok=True)
    jobs, hashes = [], {}
    for tag in ('robots','procedure'):
        file = DATA/f'api-{tag}.json'
        hashes[tag] = hashlib.sha256(file.read_bytes()).hexdigest()
        for row in json.loads(file.read_bytes())['attempts']:
            jobs.append((tag,row,dest))
    plan = dict(sources=hashes,mujoco=mujoco.__version__,script=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                protocol='Replay each response sequence from a fresh lab for every distinct sequence of dispatched skills within a run. Compare point, point with vertical gaps bisected, and letter. Stop at dispatched submit or final response. No policy queries or added actions. Verify all original accepted skills, simulation times, predicates and submissions before comparing. These are fixed-response diagnostics, not counterfactual model completion rates.')
    with (dest/'plan.json').open('x') as out:
        json.dump(plan,out,indent=2)
    with multiprocessing.get_context("spawn").Pool(1, maxtasksperchild=1) as pool:
        for r in pool.imap(work,jobs):
            print(*r,flush=True)


if __name__ == '__main__':
    main()
