from pathlib import Path
import sys,hashlib,json,gc
import numpy as np
from PIL import Image
import replay_recenter as run
import mujoco as mj
D=Path(sys.argv[1]).resolve()
for name in ('frames','runs'):(D/name).mkdir(parents=True,exist_ok=True)
research=Path(__file__).resolve().parents[1]/'dist/research'
past=json.loads((research/'return-offset-20261220.json').read_bytes())['runs']
fresh=json.loads((research/'gap-feedback-20261220.json').read_bytes())['runs']
rows={(r['seed'],r['delay']):r for r in past+fresh if r.get('branch','direct')=='direct' and r['offset']==0}
assert len(rows)==80
assert mj.__version__=='3.3.0'
orig=mj.MjSpec.compile
def compile_arena(self):
    self.memory=64*1024**2
    return orig(self)
mj.MjSpec.compile=compile_arena
class Done(Exception):pass
class Camera(run.Track):
    def checkpoint(self,skill):
        ev=super().checkpoint(skill)
        if skill not in ('grip_tube','recenter'):return ev
        x=self.expert;d=x.data
        actual=hashlib.sha256(d.qpos.tobytes()+d.qvel.tobytes()+d.ctrl.tobytes()).hexdigest()
        assert actual==ref[skill]['qpos_sha256']
        record['states'][skill]=actual
        main=self.render().copy()
        a=mj.MjvCamera()
        mj.mjv_defaultCamera(a)
        a.lookat[:]=[.318,-.20,.96]
        a.azimuth=0;a.elevation=-18;a.distance=.25
        self.renderer.update_scene(d,camera=a)
        for label,frame in [('screen',main),('slot',self.renderer.render())]:
            im=Image.fromarray(frame).resize((696,522),Image.Resampling.LANCZOS)
            tag=skill+'-'+label
            im.save(D/'frames'/f'{name}-{tag}.png')
            record['frames'][tag]=hashlib.sha256(im.tobytes()).hexdigest()
        if skill=='recenter':raise Done
        return ev
run.Track=Camera
for start,n in [(2101,8),(2201,8),(2301,8),(2401,16)]:
    for seed in range(start,start+n):
        for delay in (200,225):
            if (D/'STOP').exists():sys.exit()
            name=f'{seed}-{delay}'
            dest=D/'runs'/f'{name}.json'
            if dest.exists():continue
            row=rows[seed,delay]
            ref={e['skill']:e for e in row['events']}
            record=dict(seed=seed,delay=delay,states={},frames={})
            try: run.run(seed,4,delay,3,'recenter',offset=0)
            except Done: pass
            assert len(record['frames'])==4 and len(record['states'])==2
            dest.with_suffix('.tmp').write_text(json.dumps(record)+'\n')
            dest.with_suffix('.tmp').replace(dest)
            print(name,record['frames']['recenter-screen'][:10],flush=True)
            gc.collect()
