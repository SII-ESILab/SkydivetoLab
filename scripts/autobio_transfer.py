"""Original AutoBio rack-to-rack centrifuge tube transfer with stepwise skills."""
import argparse, hashlib, json, os, pathlib, sys, time, uuid
from functools import partial
from http.server import ThreadingHTTPServer
from autobio_bridge import NativeLab, NativeWorker, Handler, ROOT

SKILLS=('open_gripper','approach_tube','grip_tube','lift_tube','transfer_tube','lower_tube','release_tube','withdraw','submit')
class TransferLab(NativeLab):
    def __init__(self,source,seed=17,video=None,fps=30):
        self.source=pathlib.Path(source).resolve();os.environ.setdefault('MUJOCO_GL','egl')
        os.chdir(self.source);sys.path.insert(0,str(self.source))
        import mujoco
        from transfer_centrifuge_tube import Insert
        self.mj=mujoco;self.expert=Insert.Expert(Insert.load())
        self.renderer=None;self.writer=None;self.video=video;self.fps=fps;self.publish_frame=None
        self.source_hash=hashlib.sha256((self.source/'transfer_centrifuge_tube.py').read_bytes()).hexdigest()
        self.original_step=self.expert.step_and_log;self.expert.step_and_log=self.step;self.reset(seed)
    def reset(self,seed=17):
        if type(seed)is not int or not 0<=seed<=4294967295:raise ValueError('Invalid seed')
        if self.writer:self.writer.close();self.writer=None
        x=self.expert;self.seed=seed;x.reset(seed);x.arm.ik.initial_qpos=x.data.qpos[x.arm.jnt_span].copy()
        self.events=[];self.sealed=False;self.started=time.monotonic();self.sealed_wall=None
        self.run_id=str(uuid.uuid4());self.last_frame=-1;self.next_frame=0;self.grasp_height=None
        if self.video:
            import imageio_ffmpeg
            self.video.parent.mkdir(parents=True,exist_ok=True)
            self.writer=imageio_ffmpeg.write_frames(str(self.video),(960,720),fps=self.fps,codec='libx264',pix_fmt_out='yuv420p',output_params=['-movflags','+faststart']);self.writer.send(None)
        return self.state()
    def render(self):
        if self.renderer is None:self.renderer=self.mj.Renderer(self.expert.model,height=720,width=960)
        self.renderer.update_scene(self.expert.data,camera='table_cam_front');return self.renderer.render()
    def state(self):
        x=self.expert
        return {'project':'AutoBio','task':'tube_transfer','seed':self.seed,'run_id':self.run_id,
                'interface':'screen UI / high-level controller skills','sim_s':round(float(x.data.time),3),
                'native_success':bool(x.check()),'sealed':self.sealed,'actions':len(self.events),
                'budget':24,'history':list(self.events),'instruction':x.task_info['prefix'],
                'wall_s':self.sealed_wall if self.sealed else round(time.monotonic()-self.started,3)}
    def action(self,name):
        if name not in SKILLS:raise ValueError('Unknown skill')
        if self.sealed:raise ValueError('Run already submitted')
        if len(self.events)>=24:raise ValueError('Action budget exhausted')
        from kinematics import Pose
        import numpy as np
        x=self.expert;before=float(x.data.time);start=time.monotonic();at=start-self.started
        if name=='open_gripper':x.gripper_control(0)
        elif name=='approach_tube':
            goal=x.object.get_end_effector_pose(x.data);pre=Pose(goal.pos+np.array([0,0,.04]),goal.quat)
            x.path_follow(x.interpolate(x.arm.get_site_pose(x.data),pre,5));x.path_follow(x.interpolate(pre,goal,10))
        elif name=='grip_tube':
            x.gripper_control(240);self.grasp_height=x.arm.get_site_pose(x.data).pos[2]
        elif name in ('lift_tube','withdraw'):
            cur=x.arm.get_site_pose(x.data);x.path_follow(x.interpolate(cur,Pose(cur.pos+np.array([0,0,.1]),cur.quat),20))
        elif name=='transfer_tube':
            cur=x.arm.get_site_pose(x.data);pos=x.tube_end_pos.copy();pos[2]=cur.pos[2]
            x.path_follow(x.interpolate(cur,Pose(pos,cur.quat),20))
        elif name=='lower_tube':
            if self.grasp_height is None:raise ValueError('Grasp tube before lowering into destination rack')
            cur=x.arm.get_site_pose(x.data);pos=cur.pos.copy();pos[2]=self.grasp_height+.001
            x.path_follow(x.interpolate(cur,Pose(pos,cur.quat),20))
        elif name=='release_tube':x.gripper_control(0)
        else:self.sealed=True;self.sealed_wall=round(time.monotonic()-self.started,3)
        self.events.append({'action':name,'before_sim_s':round(before,3),'after_sim_s':round(float(x.data.time),3),
                            'at_wall_s':round(at,4),'wall_s':round(time.monotonic()-start,4),'native_success':bool(x.check())})
        return self.state()
    def export(self):
        r=super().export();r['implementation_sha256']=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
        r['grader_scope']='Unchanged AutoBio tube position predicate: xy distance <15 mm, height 829–831 mm; no cap or release predicate.'
        return r

class TransferHandler(Handler):
    def do_GET(self):
        self.path=self.path.replace('/api/transfer/','/api/',1)
        return super().do_GET()
    def do_POST(self):
        self.path=self.path.replace('/api/transfer/','/api/',1)
        return super().do_POST()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=pathlib.Path,default=ROOT/'.local/autobio/autobio')
    p.add_argument('--seed',type=int,default=17);p.add_argument('--port',type=int,default=8792)
    p.add_argument('--reference',type=pathlib.Path);p.add_argument('--video',type=pathlib.Path);a=p.parse_args()
    output=a.reference.resolve() if a.reference else None;video=a.video.resolve() if a.video else None
    if output:
        lab=TransferLab(a.source,a.seed,video)
        try:
            initial=lab.state()['native_success']
            for action in SKILLS:lab.action(action)
            r=lab.export();r['metadata'].update(operator='AutoBio reference controller',trial_kind='development',assistance='Fixed upstream expert sequence; no autonomous agent')
            r['negative_control_initial_success']=initial
            output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(r,indent=2)+'\n')
            print(json.dumps({'seed':a.seed,'initial_success':initial,'final_success':r['native_success'],'sim_s':r['sim_s']}),flush=True)
        finally:lab.close()
    else:
        lab=NativeWorker(lambda:TransferLab(a.source,a.seed,video))
        print(f'AutoBio transfer: http://127.0.0.1:{a.port}/transfer.html',flush=True)
        try:ThreadingHTTPServer(('127.0.0.1',a.port),partial(TransferHandler,lab=lab)).serve_forever()
        finally:lab.close()
