"""Compare an extra open-close cycle with an equal wait after lateral return."""
from pathlib import Path
import gc, json, sys
from replay_recenter import mj,run

if __name__=='__main__':
    assert mj.__version__=='3.3.0'
    original=mj.MjSpec.compile
    def compile_arena(self):
        self.memory=64*1024**2
        return original(self)
    mj.MjSpec.compile=compile_arena
    out=Path(sys.argv[1]).resolve()
    start=int(sys.argv[2])
    assert start in (2101,2201)
    (out/'runs').mkdir(parents=True,exist_ok=True)
    for k in range(2):
        for seed in range(start,start+8):
            delay=[200,225][(seed+k)%2]
            variants=['settle','regrip']
            if (seed//2+k)%2:
                variants.reverse()
            if start==2201:
                variants.insert((seed+k)%3,'direct')
            for variant in variants:
                if (out/'STOP').exists(): sys.exit()
                f=out/'runs'/f'{seed}-{delay}-{variant}.json'
                if f.exists(): continue
                r=run(seed,4,delay,3,'recenter',None if variant=='direct' else variant)
                f.with_suffix('.part').write_text(json.dumps(r)+'\n')
                f.with_suffix('.part').replace(f)
                print(seed,delay,variant,r.get('abort','ok'),r['events'][-2]['predicate'],
                      r['events'][-1]['predicate'],sum(r['warnings']),flush=True)
                gc.collect()

