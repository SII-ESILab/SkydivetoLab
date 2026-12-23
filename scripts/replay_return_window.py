"""Timing of a lateral return after a premature horizontal move."""
from pathlib import Path
import gc, json, sys
from replay_recenter import mj, run

if __name__ == '__main__':
    assert mj.__version__ == '3.3.0'
    original = mj.MjSpec.compile

    def compile_arena(self):
        self.memory = 64*1024**2
        return original(self)

    mj.MjSpec.compile = compile_arena
    out = Path(sys.argv[1]).resolve()
    (out/'runs').mkdir(parents=True, exist_ok=True)
    modes = ['immediate','wait','recenter']
    for block in range(4):
        for i in range(8):
            seed = 2101+i
            delay = (150, 175, 200, 225)[(i+block)%4]
            shift = (i+block)%3
            for mode in modes[shift:]+modes[:shift]:
                if (out/'STOP').exists():
                    sys.exit()
                f = out/'runs'/f'{seed}-{delay}-{mode}.json'
                if f.exists():
                    continue
                row = run(seed,4,delay,3,mode)
                f.with_suffix('.part').write_text(json.dumps(row)+'\n')
                f.with_suffix('.part').replace(f)
                print(seed,delay,mode,row.get('abort','ok'),row['events'][-2]['predicate'],
                      row['events'][-1]['predicate'],sum(row['warnings']),flush=True)
                gc.collect()

