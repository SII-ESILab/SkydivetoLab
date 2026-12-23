"""Original AutoBio dual-arm cap removal exposed as expert-derived skills."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import uuid
from functools import partial
from http.server import ThreadingHTTPServer

from autobio_bridge import NativeLab, NativeWorker, Handler, ROOT

SKILLS=('open_grippers','approach_cap','grip_cap','lift_to_workspace',
        'support_tube','grip_tube','unscrew_cap','submit')


class UnscrewLab(NativeLab):
    def __init__(self, source, seed=17, video=None, fps=30):
        self.source=Path(source).resolve()
        os.environ.setdefault('MUJOCO_GL','egl')
        os.chdir(self.source);sys.path.insert(0,str(self.source))
        import mujoco
        from screw_loosen import ScrewLoose
        self.mj=mujoco
        self.expert=ScrewLoose.Expert(ScrewLoose.load())
        self.renderer=None;self.writer=None;self.video=video;self.fps=fps;self.publish_frame=None
        self.source_hash=hashlib.sha256((self.source/'screw_loosen.py').read_bytes()).hexdigest()
        self.original_step=self.expert.step_and_log
        self.expert.step_and_log=self.step
        self.reset(seed)

    def reset(self,seed=17):
        if type(seed)is not int or not 0<=seed<=4294967295:raise ValueError('Invalid seed')
        if self.writer:self.writer.close();self.writer=None
        import numpy as np
        from kinematics import Pose
        x=self.expert;self.seed=seed;x.reset(seed)
        x.arm1.ik.initial_qpos=x.data.qpos[x.arm1.jnt_span]
        x.arm2.ik.initial_qpos=x.data.qpos[x.arm2.jnt_span]
        self.q1=np.array([.7071,0,.7071,0]);self.q1/=np.linalg.norm(self.q1)
        self.q2=np.array([.7071,0,0,.7071]);self.q2/=np.linalg.norm(self.q2)
        self.goal=Pose(pos=x.object.randomsphere(0,0,1.05,.05),quat=self.q1)
        self.events=[];self.sealed=False;self.started=time.monotonic();self.sealed_wall=None
        self.run_id=str(uuid.uuid4());self.last_frame=-1;self.next_frame=0
        if self.video:
            import imageio_ffmpeg
            self.video.parent.mkdir(parents=True,exist_ok=True)
            self.writer=imageio_ffmpeg.write_frames(str(self.video),(960,720),fps=self.fps,
                codec='libx264',pix_fmt_out='yuv420p',output_params=['-movflags','+faststart'])
            self.writer.send(None)
        return self.state()

    def render(self):
        if self.renderer is None:self.renderer=self.mj.Renderer(self.expert.model,height=720,width=960)
        self.renderer.update_scene(self.expert.data,camera='table_cam_front')
        return self.renderer.render()

    def state(self):
        x=self.expert
        return {'project':'AutoBio','task':'screw_loosen','seed':self.seed,'run_id':self.run_id,
                'interface':'screen UI / high-level controller skills','sim_s':round(float(x.data.time),3),
                'native_success':bool(x.check()),'sealed':self.sealed,'actions':len(self.events),
                'budget':24,'history':list(self.events),'instruction':x.task_info['prefix'],
                'cap_body_height_m':round(float(x.object.get_cap_pose(x.data).pos[2]-x.object.get_body_pose(x.data).pos[2]),6),
                'wall_s':self.sealed_wall if self.sealed else round(time.monotonic()-self.started,3)}

    def action(self,name):
        if name not in SKILLS:raise ValueError('Unknown skill')
        if self.sealed:raise ValueError('Run already submitted')
        if len(self.events)>=24:raise ValueError('Action budget exhausted')
        from kinematics import Pose
        x=self.expert;before=float(x.data.time);start=time.monotonic();at=start-self.started
        if name=='open_grippers':
            x.gripper_control(.030,x.arm1);x.gripper_control(.030,x.arm2)
        elif name=='approach_cap':
            tube=x.object.get_body_pose(x.data)
            above=Pose(pos=tube.pos+(0,0,.14),quat=self.q1)
            cap=Pose(pos=above.pos+(0,0,-.015),quat=self.q1)
            support=Pose(pos=self.goal.pos+(0,-.1,-.055),quat=self.q2)
            path=x.interpolate(x.arm1.get_site_pose(x.data),above,5)
            path.extend(x.interpolate(above,cap,5)[1:])
            x.path_follow_dual(path,x.interpolate(x.arm2.get_site_pose(x.data),support,5),x.arm1,x.arm2)
        elif name=='grip_cap':x.gripper_control(.020,x.arm1)
        elif name=='lift_to_workspace':
            above=Pose(pos=x.arm1.get_site_pose(x.data).pos+(0,0,.1),quat=self.q1)
            path=x.interpolate(x.arm1.get_site_pose(x.data),above,5)
            path.extend(x.interpolate(above,self.goal,5)[1:]);x.path_follow(path,x.arm1)
        elif name=='support_tube':
            x.position_track(x.arm2,Pose(pos=self.goal.pos+(0,0,-.055),quat=self.q2),5)
        elif name=='grip_tube':x.gripper_control(.005,x.arm2)
        elif name=='unscrew_cap':
            # The original four-cycle rotation/regrasp controller is one macro.
            x.cap_loose(.020,4,x.arm1,Pose(pos=self.goal.pos+(0,0,.01),quat=self.q1))
        else:self.sealed=True;self.sealed_wall=round(time.monotonic()-self.started,3)
        self.events.append({'action':name,'before_sim_s':round(before,3),
            'after_sim_s':round(float(x.data.time),3),'at_wall_s':round(at,4),
            'wall_s':round(time.monotonic()-start,4),'native_success':bool(x.check())})
        return self.state()

    def export(self):
        record=super().export()
        record['implementation_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        record['grader_scope']='Unchanged AutoBio predicate: cap/body vertical separation >0.15m, cap-finger contact, no nut-bolt contact; not torque, sterility or independent tube-stability certification.'
        record['controller_scope']='Expert-derived object-aware dual-arm skills. Unscrew is the original four-cycle rotation/regrasp macro; no learned controller.'
        return record


class UnscrewHandler(Handler):
    def do_GET(self):
        self.path=self.path.replace('/api/unscrew/','/api/',1);return super().do_GET()
    def do_POST(self):
        self.path=self.path.replace('/api/unscrew/','/api/',1);return super().do_POST()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'.local/autobio/autobio')
    parser.add_argument('--seed',type=int,default=17)
    parser.add_argument('--port',type=int,default=8793)
    parser.add_argument('--reference',type=Path)
    parser.add_argument('--video',type=Path)
    parser.add_argument('--fps',type=int,default=30)
    args=parser.parse_args()
    output=args.reference.resolve() if args.reference else None
    video=args.video.resolve() if args.video else None
    if output:
        lab=UnscrewLab(args.source,args.seed,video,args.fps)
        try:
            initial=lab.state()['native_success']
            for action in SKILLS:lab.action(action)
            record=lab.export();record['negative_control_initial_success']=initial
            record['metadata'].update(operator='AutoBio expert-derived reference',trial_kind='development',
                assistance=record['controller_scope'])
            output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(record,indent=2)+'\n')
            print(json.dumps({'seed':args.seed,'initial_success':initial,'final_success':record['native_success'],
                              'sim_s':record['sim_s']}),flush=True)
        finally:lab.close()
    else:
        lab=NativeWorker(lambda:UnscrewLab(args.source,args.seed,video,args.fps))
        print(f'AutoBio cap removal: http://127.0.0.1:{args.port}/unscrew.html',flush=True)
        try:ThreadingHTTPServer(('127.0.0.1',args.port),partial(UnscrewHandler,lab=lab)).serve_forever()
        finally:lab.close()
