"""Run three equally timed horizontal corrections on each start and interruption."""
from pathlib import Path
import sys, gc, json
from replay_recenter import run, mj

if __name__=='__main__':
    assert mj.__version__=='3.3.0'
    original=mj.MjSpec.compile
    def compile_arena(self):
        self.memory=64*1024**2
        return original(self)
    mj.MjSpec.compile=compile_arena
    d=Path(sys.argv[1]).resolve()
    (d/'runs').mkdir(parents=True,exist_ok=True)

    for k in [0,1]:
        for j in range(8):
            for cohort in [2101,2201]:
                seed=cohort+j
                delay=[200,225][(j+k)%2]
                for a in range(3):
                    offset=[0,3,-3][(a+j+k+cohort//100)%3]
                    if (d/'STOP').exists():sys.exit()
                    f=d/'runs'/f'{seed}-{delay}-{offset}.json'
                    if f.exists():continue
                    r=run(seed,4,delay,3,'recenter',offset=offset)
                    f.with_suffix('.part').write_text(json.dumps(r)+'\n')
                    f.with_suffix('.part').replace(f)
                    print(seed,delay,offset,r.get('abort','ok'),r['events'][-2]['predicate'],round(r['residual'],3),sum(r['warnings']),flush=True)
                    gc.collect()
