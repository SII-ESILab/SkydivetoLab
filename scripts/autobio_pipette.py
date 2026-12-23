"""AutoBio original dual-UR5e pipetting task, controller skills and checker."""
import argparse,hashlib,json,os,pathlib,sys,time
from functools import partial
from http.server import ThreadingHTTPServer
from autobio_bridge import NativeLab,NativeWorker,Handler,ROOT,COMMIT
SKILLS=('approach_tube','grip_tube','present_tube','align_pipette','press_plunger','lower_tip','aspirate','withdraw_tip','submit')
class PipetteLab(NativeLab):
 def __init__(self,source,seed=17,video=None,fps=30):
  self.source=pathlib.Path(source).resolve();os.environ.setdefault('MUJOCO_GL','egl');os.chdir(self.source);sys.path.insert(0,str(self.source))
  import mujoco
  from mani_pipette import Pipette
  self.mj=mujoco;self.expert=Pipette.Expert(Pipette.load());self.renderer=None;self.writer=None;self.video=video;self.fps=fps;self.publish_frame=None
  self.source_hash=hashlib.sha256((self.source/'mani_pipette.py').read_bytes()).hexdigest();self.original_step=self.expert.step_and_log;self.expert.step_and_log=self.step;self.reset(seed)
 def reset(self,seed=17):
  if type(seed)is not int or not 0<=seed<=4294967295:raise ValueError('Invalid seed')
  if self.writer:self.writer.close();self.writer=None
  self.seed=seed;self.expert.reset(seed);x=self.expert
  for arm in [x.arm1,x.arm2]:arm.ik.initial_qpos=x.data.qpos[arm.jnt_span].copy()
  self.events=[];self.sealed=False;self.started=time.time();self.last_frame=-1;self.next_frame=0;self.eef=None;self.goal=None
  if self.video:
   import imageio_ffmpeg
   self.video.parent.mkdir(parents=True,exist_ok=True);self.writer=imageio_ffmpeg.write_frames(str(self.video),(800,600),fps=self.fps,codec='libx264',pix_fmt_out='yuv420p',output_params=['-movflags','+faststart']);self.writer.send(None)
  self.step({})
  from kinematics import Pose
  import numpy as np
  self.eef=x.object.get_eefpose_lever(x.object.get_body_pose(x.data),mode='tube')
  self.goal=Pose(x.object.randomsphere(0,0,1.15,.02),np.array([0.,0,0,1]))
  if self.writer:self.capture_frame()
  return self.state()
 def step(self,info):
  self.original_step(info);self.expert.check() # Preserve upstream stateful below-liquid / draw detection at every physics step.
  if (self.writer or self.publish_frame) and self.expert.data.time>=self.next_frame-1e-8:self.capture_frame()
 def render(self):
  if self.renderer is None:self.renderer=self.mj.Renderer(self.expert.model,height=600,width=800)
  self.renderer.update_scene(self.expert.data,camera='table_cam_front');return self.renderer.render()
 def state(self):
  x=self.expert;return {'project':'AutoBio','task':'pipette','seed':self.seed,'interface':'screen UI / original high-level controller skills','sim_s':round(float(x.data.time),3),'native_success':bool(x.check()),'sealed':self.sealed,'actions':len(self.events),'budget':20,'history':list(self.events),'below_liquid':bool(x.below_liquid),'liquid_drawn':bool(x.liquid_drawn)}
 def action(self,name):
  if name not in SKILLS:raise ValueError('Unknown skill')
  if self.sealed:raise ValueError('Run already submitted')
  if len(self.events)>=20:raise ValueError('Action budget exhausted')
  from kinematics import Pose
  import numpy as np
  x=self.expert;before=float(x.data.time);started=time.time()
  if name=='approach_tube':x.path_follow(x.interpolate(x.arm2.get_site_pose(x.data),self.eef,5),x.arm2)
  elif name=='grip_tube':x.gripper_control(225,x.arm2)
  elif name=='present_tube':
   lift=Pose(x.arm2.get_site_pose(x.data).pos+np.array([0,0,.08]),self.eef.quat);target=Pose(self.goal.pos-np.array([0,0,.1]),self.eef.quat)
   path=x.interpolate(x.arm2.get_site_pose(x.data),lift,5);path.extend(x.interpolate(lift,target,5)[1:]);x.path_follow(path,x.arm2)
  elif name=='align_pipette':x.path_follow(x.interpolate(x.arm1.get_site_pose(x.data),self.goal,5),x.arm1)
  elif name=='press_plunger':x.pipette_ctrl(mode='push')
  elif name=='lower_tip':x.move_to(Pose(x.object.get_body_pose(x.data).pos+np.array([0,0,x.compute_liquid_height(x.data)-.01]),self.goal.quat),x.arm1,5)
  elif name=='aspirate':x.pipette_ctrl(mode='pull')
  elif name=='withdraw_tip':x.move_to(Pose(x.arm1.get_site_pose(x.data).pos+np.array([0,0,.1]),self.goal.quat),x.arm1,5)
  else:self.sealed=True
  self.events.append({'action':name,'before_sim_s':round(before,3),'after_sim_s':round(float(x.data.time),3),'wall_s':round(time.time()-started,4),'native_success':bool(x.check())});return self.state()
class PipetteHandler(Handler):
 def do_GET(self):
  if self.path.startswith('/api/pipette/'):self.path=self.path.replace('/api/pipette/','/api/',1)
  return super().do_GET()
 def do_POST(self):
  if self.path.startswith('/api/pipette/'):self.path=self.path.replace('/api/pipette/','/api/',1)
  return super().do_POST()
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=pathlib.Path,default=ROOT/'.local/autobio/autobio');p.add_argument('--seed',type=int,default=17);p.add_argument('--port',type=int,default=8770);p.add_argument('--reference',type=pathlib.Path);p.add_argument('--video',type=pathlib.Path);a=p.parse_args();output=a.reference.resolve() if a.reference else None;video=a.video.resolve() if a.video else None
 lab=PipetteLab(a.source,a.seed,video)
 try:
  if output:
   for skill in SKILLS:
    s=lab.action(skill);print(skill,s['native_success'],s['sim_s'],s['below_liquid'],s['liquid_drawn'],flush=True)
   r=lab.export();r['metadata'].update(operator='reference-controller',trial_kind='development',assistance='fixed sequence of original controller skills',official_skydive=False);output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(r,indent=2));print('native_success',r['native_success'])
  else:
   lab.close();lab=NativeWorker(lambda:PipetteLab(a.source,a.seed,video));print(f'AutoBio pipetting: http://127.0.0.1:{a.port}/pipette.html',flush=True);ThreadingHTTPServer(('127.0.0.1',a.port),partial(PipetteHandler,lab=lab)).serve_forever()
 finally:lab.close()
