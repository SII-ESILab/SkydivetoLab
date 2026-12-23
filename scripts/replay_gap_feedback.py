"""Run direct lift, extra correction and equal wait for the two held-out cohorts."""
import gc,json,sys
from pathlib import Path
from replay_recenter import run,mj

if __name__=='__main__':
    assert mj.__version__=='3.3.0'
    original=mj.MjSpec.compile
    def compile_arena(self):
        self.memory=64*1024**2
        return original(self)
    mj.MjSpec.compile=compile_arena
    d=Path(sys.argv[1]).resolve()
    (d/'runs').mkdir(parents=True,exist_ok=True)

    start=int(sys.argv[2])
    assert start in (2301,2401)
    for k in range(2):
        for n in range(8 if start==2301 else 16):
            seed=start+n
            delay=[200,225][(n+k)%2]
            for j in range(3):
                tag=['direct','move','wait'][(n+j+k)%3]
                if (d/'STOP').exists():sys.exit()
                f=d/'runs'/f'{seed}-{delay}-{tag}.json'
                if f.exists():continue
                r=run(seed,4,delay,3,'recenter',variant=tag,offset=0)
                f.with_suffix('.part').write_text(json.dumps(r)+'\n')
                f.with_suffix('.part').replace(f)
                print(seed,delay,tag,r['flag'],r['added'],r.get('abort','ok'),r['events'][-2]['predicate'],r['events'][-1]['predicate'],sum(r['warnings']),flush=True)
                gc.collect()
