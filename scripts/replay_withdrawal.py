"""Replay the four combinations of turns six and seven in transfer trace 09."""
import gc
import json
import os
from pathlib import Path
import sys

from PIL import Image
from lift_height import Meter, ROOT
from audit_release_contact import measure
from verify_withdrawal import schedules, SEEDS


def replay(seed, seq, row, ref, dest, name):
    lab = Meter(ROOT/'.local/autobio/autobio',seed)
    try:
        assert lab.source_hash == row['source_sha256'] and lab.expert.dt == .002
        lab.steps = lab.reversals = 0
        lab.peak = 0.
        log = []
        for turn, skill in [*seq,(9,'hold')]:
            if turn==9:
                lab.expert.wait(500)
            else:
                lab.action(skill)
            ev = lab.checkpoint(skill)
            ev.update(measure(lab))
            log.append(ev)
            if turn<=8 and seed==211:
                old = ref['events'][turn-1]
                assert old['error'] is None and old['passed']==ev['predicate']
                assert old['sim_s']==lab.state()['sim_s']
                if turn in (5,6,7):
                    Image.fromarray(lab.render()).save(dest/'frames'/f'{name}-{turn}.png')
        return dict(seed=seed,choices=list(map(int,name[-2:])),source_sha256=lab.source_hash,
                    mujoco=lab.mj.__version__,events=log)
    finally:
        lab.close()
        os.chdir(ROOT)


if __name__=='__main__':
    folder = Path(sys.argv[1]).resolve()
    for part in ('runs','frames'):
        (folder/part).mkdir(exist_ok=True,parents=True)
    options = schedules()
    for seed in SEEDS:
        for tag,(seq,row,ref) in options.items():
            if (folder/'STOP').exists():
                sys.exit()
            name = f'{seed}-{tag}'
            file = folder/'runs'/(name+'.json')
            if file.exists():
                continue
            rec = replay(seed,seq,row,ref,folder,name)
            file.with_suffix('.tmp').write_text(json.dumps(rec)+'\n')
            file.with_suffix('.tmp').replace(file)
            print(name,rec['events'][-2]['predicate'],flush=True)
            gc.collect()
