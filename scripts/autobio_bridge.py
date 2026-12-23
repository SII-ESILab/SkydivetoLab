"""Local screen UI bridge to AutoBio's original physics, motion planner and grader.

The button interface exposes high-level controller skills. Reference runs are
controller demonstrations, not autonomous agent or official Skydive scores.
"""
import argparse, hashlib, io, json, os, pathlib, sys, time, queue, threading
from concurrent.futures import Future
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMMIT = '08504213356cbfe9a82bcd33a43cd282945a45df'
SKILLS = ('approach_handle', 'grip_handle', 'lower_lid', 'release_handle',
          'approach_knob', 'grip_knob', 'tighten_knob', 'submit')

class NativeLab:
    def __init__(self, source, seed=17, video=None, fps=30):
        self.source = pathlib.Path(source).resolve()
        if not (self.source / 'mani_thermal_cycler.py').exists():
            raise RuntimeError('Run python3 scripts/setup_autobio.py first')
        os.environ.setdefault('MUJOCO_GL', 'egl')
        os.chdir(self.source); sys.path.insert(0, str(self.source))
        import mujoco
        from mani_thermal_cycler import ThermalCyclerManipulate
        self.mj = mujoco
        self.expert = ThermalCyclerManipulate.Expert(ThermalCyclerManipulate.load())
        self.renderer = None; self.writer = None; self.video = video; self.fps=fps; self.publish_frame=None
        self.source_hash = hashlib.sha256((self.source / 'mani_thermal_cycler.py').read_bytes()).hexdigest()
        self.original_step = self.expert.step_and_log
        self.expert.step_and_log = self.step
        self.reset(seed)

    def reset(self, seed=17):
        if type(seed) is not int or not 0 <= seed <= 4294967295: raise ValueError('Invalid seed')
        if self.writer: self.writer.close(); self.writer = None
        if hasattr(self, 'handle_path'): del self.handle_path
        self.seed = seed; self.expert.reset(seed)
        self.expert.arm.ik.initial_qpos = self.expert.data.qpos[self.expert.arm.jnt_span].copy()
        self.events = []; self.sealed = False; self.started = time.time(); self.last_frame = -1; self.next_frame=0
        if self.video:
            import imageio_ffmpeg
            self.video.parent.mkdir(parents=True, exist_ok=True)
            self.writer = imageio_ffmpeg.write_frames(str(self.video), (800, 600), fps=self.fps,
                codec='libx264', pix_fmt_out='yuv420p', output_params=['-movflags', '+faststart'])
            self.writer.send(None)
            self.capture_frame()
        return self.state()

    def step(self, info):
        self.original_step(info)
        if (self.writer or self.publish_frame) and self.expert.data.time >= self.next_frame - 1e-8:
            self.capture_frame()

    def render(self):
        if self.renderer is None:
            self.renderer = self.mj.Renderer(self.expert.model, height=600, width=800)
        self.renderer.update_scene(self.expert.data, camera='table_cam_left')
        return self.renderer.render()

    def capture_frame(self):
        frame=self.render(); self.last_frame = float(self.expert.data.time); self.next_frame=max(self.next_frame+1/self.fps,self.last_frame)
        if self.writer: self.writer.send(frame.tobytes())
        if self.publish_frame:
            from PIL import Image
            out=io.BytesIO(); Image.fromarray(frame).save(out,format="PNG"); self.publish_frame(self.state(),out.getvalue())

    def png(self):
        from PIL import Image
        out = io.BytesIO(); Image.fromarray(self.render()).save(out, format='PNG'); return out.getvalue()

    def state(self):
        x = self.expert; instrument = x.instrument
        q = x.data.qpos[[instrument.lid_qposadr, instrument.lever_qposadr]]
        return {'project': 'AutoBio', 'task': 'thermal_cycler_close', 'seed': self.seed,
                'interface': 'screen UI / high-level controller skills', 'sim_s': round(float(x.data.time), 3),
                'lid_rad': round(float(q[0]), 5), 'lever_rad': round(float(q[1]), 5),
                'native_success': bool(x.check()), 'sealed': self.sealed,
                'actions': len(self.events), 'budget': 16, 'history': self.events}

    def action(self, name):
        if name not in SKILLS: raise ValueError('Unknown skill')
        if self.sealed: raise ValueError('Run already submitted. Reset for another run.')
        if len(self.events) >= 16: raise ValueError('Action budget exhausted. Reset for another run.')
        x = self.expert; before = float(x.data.time); started = time.time()
        if name == 'approach_handle':
            target = x.instrument.get_eef_pose(x.data, loc='lever', mode='1/detach')
            x.path_follow(x.interpolate2(x.arm.get_site_pose(x.data), target, num_steps=10))
            x.move_to(x.instrument.get_eef_pose(x.data, loc='lever', mode='1/grip'), num_steps=2)
        elif name == 'grip_handle': x.gripper_control(240)
        elif name == 'lower_lid':
            self.handle_path = x.instrument.lever_path(x.data, mode='1/close')
            x.path_follow(self.handle_path[:-1])
        elif name == 'release_handle':
            if not hasattr(self, 'handle_path'): raise ValueError('No handle trajectory yet')
            x.gripper_control(0); x.move_to(self.handle_path[-1], num_steps=5)
        elif name == 'approach_knob':
            x.move_to(x.instrument.get_eef_pose(x.data, loc='knob', mode='detach'), 5)
            x.move_to(x.instrument.get_eef_pose(x.data, loc='knob', mode='grip'), 3)
        elif name == 'grip_knob': x.gripper_control(240)
        elif name == 'tighten_knob':
            path = x.instrument.knob_path(x.data, mode='tighten')
            x.move_to(path[1], 5); x.gripper_control(100)
            x.move_to(x.instrument.get_eef_pose(x.data, loc='knob', mode='detach'), 5)
        elif name == 'submit': self.sealed = True
        event = {'action': name, 'before_sim_s': before, 'after_sim_s': float(x.data.time),
                 'wall_s': round(time.time() - started, 4), 'native_success': bool(x.check())}
        self.events.append(event)
        return self.state()

    def export(self):
        return {'schema': 'skydive-lab.native.v1', 'upstream_commit': COMMIT,
                'task_source_sha256': self.source_hash, 'mujoco_version': self.mj.__version__,
                'metadata': {'operator': 'unassigned', 'trial_kind': 'unassigned',
                             'assistance': 'not recorded', 'interface_level': 'high-level controller skills'},
                **self.state()}

    def close(self):
        if self.writer: self.writer.close(); self.writer = None
        if self.renderer: self.renderer.close(); self.renderer = None

class NativeWorker:
    """Own MuJoCo and its renderer on one thread; serve cached frames during actions."""
    def __init__(self, factory):
        self.commands=queue.Queue(); self.lock=threading.Lock(); self.ready=threading.Event()
        self.current={}; self.frame=b''; self.error=None
        self.thread=threading.Thread(target=self.run,args=(factory,),daemon=True); self.thread.start()
        if not self.ready.wait(60): raise RuntimeError('Native environment startup timed out')
        if self.error: raise RuntimeError(self.error)
    def publish(self,state,frame):
        with self.lock: self.current=state; self.frame=frame
    def run(self,factory):
        try:
            lab=factory(); lab.publish_frame=self.publish; lab.capture_frame(); self.ready.set()
        except Exception as error: self.error=error; self.ready.set(); return
        try:
            while True:
                name,args,future=self.commands.get()
                try:
                    if name=='close': future.set_result(None); break
                    value=getattr(lab,name)(*args); lab.capture_frame(); future.set_result(value)
                except Exception as error: future.set_exception(error)
        finally: lab.close()
    def call(self,name,*args):
        result=Future(); self.commands.put((name,args,result)); return result.result(timeout=120)
    def state(self):
        with self.lock: return dict(self.current)
    def png(self):
        with self.lock: return self.frame
    def action(self,name): return self.call('action',name)
    def reset(self,seed): return self.call('reset',seed)
    def export(self): return self.call('export')
    def close(self):
        if self.thread.is_alive(): self.call('close'); self.thread.join(timeout=10)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, lab, **kwargs):
        self.lab = lab; super().__init__(*args, directory=str(ROOT / 'dist'), **kwargs)

    def reply(self, obj, status=200):
        data = json.dumps(obj).encode(); self.send_response(status)
        self.send_header('Content-Type', 'application/json'); self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        route = self.path.split('?')[0]
        if route == '/api/state': return self.reply(self.lab.state())
        if route == '/api/export': return self.reply(self.lab.export())
        if route == '/api/frame.png':
            data = self.lab.png(); self.send_response(200); self.send_header('Content-Type', 'image/png')
            self.send_header('Cache-Control', 'no-store'); self.send_header('Content-Length', str(len(data)))
            self.end_headers(); self.wfile.write(data); return
        return super().do_GET()

    def do_POST(self):
        origin = self.headers.get('Origin')
        if origin and origin != 'http://' + self.headers.get('Host', ''):
            return self.reply({'error': 'Same-origin requests only'}, 403)
        if self.headers.get_content_type() != 'application/json': return self.reply({'error': 'JSON required'}, 415)
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 4096: raise ValueError('Invalid request size')
            body = json.loads(self.rfile.read(length))
            if self.path == '/api/action': result = self.lab.action(body.get('action'))
            elif self.path == '/api/reset': result = self.lab.reset(body.get('seed', 17))
            else: return self.reply({'error': 'Unknown route'}, 404)
            self.reply(result)
        except (ValueError, RuntimeError, KeyError, AttributeError) as e:
            self.reply({'error': str(e), 'state': self.lab.state()}, 400)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=pathlib.Path, default=ROOT / '.local/autobio/autobio')
    parser.add_argument('--seed', type=int, default=17); parser.add_argument('--port', type=int, default=8766)
    parser.add_argument('--reference', type=pathlib.Path); parser.add_argument('--video', type=pathlib.Path)
    parser.add_argument('--verify', type=pathlib.Path)
    args = parser.parse_args()
    reference = args.reference.resolve() if args.reference else None
    video = args.video.resolve() if args.video else None
    previous = json.loads(args.verify.read_text()) if args.verify else None
    lab = NativeLab(args.source, previous['seed'] if previous else args.seed, video)
    try:
        if reference or previous:
            actions = [e['action'] for e in previous['history']] if previous else SKILLS
            if previous and previous['task_source_sha256'] != lab.source_hash: raise RuntimeError('Source changed')
            for action in actions: lab.action(action)
            run = lab.export()
            if previous:
                if previous.get('schema') != run['schema'] or previous.get('upstream_commit') != COMMIT:
                    raise RuntimeError('Record schema or upstream version mismatch')
                if previous.get('mujoco_version') != run['mujoco_version']:
                    raise RuntimeError('MuJoCo version mismatch')
                for actual, recorded in zip(run['history'], previous['history']):
                    for key in ('action', 'before_sim_s', 'after_sim_s', 'native_success'):
                        if actual[key] != recorded[key]: raise RuntimeError(f'Replay action mismatch: {key}')
                for key in ('native_success', 'sealed', 'lid_rad', 'lever_rad', 'sim_s'):
                    if run[key] != previous[key]: raise RuntimeError(f'Replay mismatch: {key}')
                print(json.dumps({'replay_match': True, 'native_success': run['native_success']}))
            else:
                run['metadata'].update(operator='AutoBio reference controller', trial_kind='reference_controller',
                                       assistance='fixed reference sequence; no autonomous agent')
                reference.parent.mkdir(parents=True, exist_ok=True)
                reference.write_text(json.dumps(run, indent=2) + '\n')
                print(json.dumps({'file': str(reference), 'native_success': run['native_success'], 'sim_s': run['sim_s']}))
        else:
            print(f'AutoBio native panel: http://127.0.0.1:{args.port}/native.html', flush=True)
            lab.close(); lab=NativeWorker(lambda: NativeLab(args.source,args.seed,video)); ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, lab=lab)).serve_forever()
    finally: lab.close()
