"""Portable scientific robot tasks. MuJoCo task ports, not upstream simulators.

LabUtopia positional criteria are ported from its MIT-licensed controllers.
Labimus covers the first four operations of its published weighing workflow.
A proximity-gated weld assists grasping; this is a high-level skill benchmark.
"""
import argparse, hashlib, io, json, math, os, pathlib, queue, threading, time, uuid
from concurrent.futures import Future
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import xml.etree.ElementTree as ET
os.environ.setdefault('MUJOCO_GL', 'egl')
import mujoco as mj
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[1]
PANDA = ROOT / '.local/menagerie/franka_emika_panda'
TASKS = {
 'labutopia-pick': {'name': 'Reagent bottle pickup', 'project': 'LabUtopia', 'budget': 24,
   'goal': 'Lift the reagent bottle more than 100 mm above its starting position.',
   'reference': ['approach_object','descend','grasp','lift','submit']},
 'labutopia-transport': {'name': 'Beaker transport', 'project': 'LabUtopia', 'budget': 30,
   'goal': 'Pick up the beaker and place it on the marked platform, then withdraw the gripper.',
   'reference': ['approach_object','descend','grasp','lift','move_target','lower_target','release','retreat','submit']},
 'labimus-balance': {'name': 'Balance preparation', 'project': 'Labimus', 'budget': 36,
   'goal': 'Open the balance door, place the weighing boat, close the door, and press tare.',
   'reference': ['open_door','approach_object','descend','grasp','lift','move_target','lower_target','release','retreat','close_door','tare','submit']}
}
LABELS = {'approach_object':'Approach object','descend':'Lower gripper','grasp':'Grasp object',
 'lift':'Lift object','move_target':'Move above target','lower_target':'Lower onto target',
 'release':'Release object','retreat':'Withdraw gripper','open_door':'Open balance door',
 'close_door':'Close balance door','tare':'Press tare','submit':'Submit run',
 'x_plus':'X +20 mm','x_minus':'X −20 mm','y_plus':'Y +20 mm','y_minus':'Y −20 mm',
 'z_plus':'Z +20 mm','z_minus':'Z −20 mm','open_gripper':'Open gripper','close_gripper':'Close gripper'}

def add(parent, tag, **attrs):
 return ET.SubElement(parent, tag, {k:str(v) for k,v in attrs.items()})
def vector(x):return ' '.join(str(float(v)) for v in x)

def scene(task, seed):
 if not (PANDA/'panda.xml').exists():raise RuntimeError('Run python3 scripts/setup_task_ports.py first')
 root=ET.parse(PANDA/'panda.xml').getroot()
 root.find('compiler').set('meshdir',str(PANDA/'assets'))
 option=root.find('option')
 if option is None:option=add(root,'option')
 option.set('timestep','0.002');option.set('integrator','implicitfast')
 key=root.find('keyframe')
 if key is not None:root.remove(key)
 world=root.find('worldbody');world.find("body[@name='link0']").set('pos','-0.38 0 0.75')
 hand=world.find(".//body[@name='hand']")
 add(hand,'site',name='grip',pos='0 0 0.1034',size='0.004',rgba='0 0 0 0')
 asset=root.find('asset')
 add(asset,'texture',name='floor_tex',type='2d',builtin='checker',rgb1='.82 .86 .89',rgb2='.75 .8 .84',width='512',height='512')
 add(asset,'material',name='floor_mat',texture='floor_tex',texrepeat='7 7',reflectance='.08')
 add(asset,'material',name='glass_lab',rgba='.42 .8 .85 .26',specular='.8',shininess='.8')
 add(asset,'texture',name='bench_grid',type='2d',builtin='checker',rgb1='.86 .90 .92',rgb2='.81 .86 .89',width='512',height='512')
 add(asset,'material',name='bench_mat',texture='bench_grid',texrepeat='16 12',specular='.25',shininess='.4')
 add(asset,'texture',type='skybox',builtin='gradient',rgb1='.10 .17 .23',rgb2='.28 .40 .47',width='512',height='2048')
 visual=root.find('visual')
 if visual is None:visual=add(root,'visual')
 add(visual,'global',offwidth='960',offheight='640')
 add(visual,'headlight',ambient='.35 .35 .35',diffuse='.7 .7 .7',specular='.3 .3 .3')
 add(world,'light',pos='0 -1 3',dir='0 .2 -1',diffuse='.8 .82 .85',directional='true',castshadow='true')
 add(world,'geom',type='plane',size='3 3 .01',material='floor_mat')
 add(world,'geom',type='box',pos='0 0 .705',size='.88 .65 .04',material='bench_mat')
 for x in [-.75,.75]:
  for y in [-.5,.5]:add(world,'geom',type='box',pos=f'{x} {y} .34',size='.035 .035 .34',rgba='.25 .32 .38 1')
 add(world,'geom',type='box',pos='0 .64 1.02',size='.88 .025 .275',rgba='.9 .93 .94 1')
 add(world,'geom',type='box',pos='0 .55 1.2',size='.82 .1 .018',rgba='.28 .38 .43 1')
 for i in range(7):
  x=-.65+i*.19
  add(world,'geom',type='cylinder',pos=f'{x} .54 1.26',size='.028 .04',rgba=f'{.18+i*.05} .55 .62 .8',contype='0',conaffinity='0')
  add(world,'geom',type='cylinder',pos=f'{x} .54 1.31',size='.017 .013',rgba='.16 .22 .26 1',contype='0',conaffinity='0')
 # A real articulated Panda and simple locally authored lab props.
 rng=np.random.default_rng(seed)
 xy=np.array([.22,.15])+rng.uniform([-.025,-.025],[.025,.025])
 balance=task=='labimus-balance';pick=task=='labutopia-pick'
 target=np.array([.20,-.24,.841 if balance else .800])
 if balance:
  xy=np.array([.19,.21])+rng.uniform(-.02,.02,2)
  objz=.758
 else:objz=.795 if pick else .790
 body=add(world,'body',name='sample',pos=vector([*xy,objz]));add(body,'freejoint',name='sample_free')
 if pick:
  add(body,'geom',name='sample_main',type='cylinder',size='.025 .045',mass='.06',rgba='.23 .64 .55 .9',friction='1 .02 .003')
  add(body,'geom',type='cylinder',pos='0 0 .052',size='.015 .012',mass='.005',rgba='.18 .24 .3 1')
 elif balance:
  add(body,'geom',type='box',size='.028 .02 .007',mass='.003',rgba='.95 .96 .97 1',friction='1 .02 .003')
  for x,y,sx,sy in [(-.029,0,.002,.022),(.029,0,.002,.022),(0,-.022,.03,.002),(0,.022,.03,.002)]:
   add(body,'geom',type='box',pos=f'{x} {y} .008',size=f'{sx} {sy} .008',mass='.0001',rgba='.93 .95 .97 1')
 else:
  add(body,'geom',type='cylinder',size='.032 .004',pos='0 0 -.036',mass='.018',rgba='.5 .83 .87 .7',friction='1 .02 .003')
  for a in np.linspace(0,2*math.pi,20,endpoint=False):
   add(body,'geom',type='box',pos=vector([.032*math.cos(a),.032*math.sin(a),.001]),size='.0055 .002 .036',euler=f'0 0 {a+math.pi/2}',mass='.001',material='glass_lab',friction='1 .02 .003')
  add(body,'geom',type='cylinder',size='.029 .016',pos='0 0 -.015',mass='.006',rgba='.16 .65 .85 .7',contype='0',conaffinity='0')
 # Target platforms and instrument geometry.
 if balance:
  add(world,'geom',type='box',pos='.20 -.33 .781',size='.15 .2 .03',rgba='.25 .32 .4 1')
  add(world,'geom',type='cylinder',pos='.20 -.24 .822',size='.065 .012',rgba='.67 .74 .79 1')
  for x in [-.12,.45]:add(world,'geom',type='box',pos=f'{x} -.24 .94',size='.004 .14 .12',material='glass_lab')
  add(world,'geom',type='box',pos='.2 -.1 .88',size='.15 .004 .06',material='glass_lab')
  door=add(world,'body',name='door',pos='.125 -.383 .94')
  add(door,'joint',name='door_slide',type='slide',axis='1 0 0',range='0 .18',damping='2',frictionloss='.05')
  add(door,'geom',type='box',size='.075 .004 .118',mass='.08',material='glass_lab')
  add(door,'geom',name='handle',type='box',pos='0 -.012 .0',size='.012 .009 .03',mass='.01',rgba='.16 .25 .3 1')
  button=add(world,'body',name='tare_button',pos='.14 -.52 .813')
  add(button,'joint',name='tare_joint',type='slide',axis='0 0 -1',range='0 .006',stiffness='60',damping='.7',springref='0')
  add(button,'geom',type='box',size='.023 .016 .004',mass='.006',rgba='.14 .72 .61 1')
  add(world,'geom',type='box',pos='.25 -.50 .817',size='.052 .015 .006',rgba='.03 .12 .13 1')
 else:
  add(world,'geom',type='box',pos='.20 -.24 .752',size='.085 .085 .008',rgba='.12 .67 .65 1')
  add(world,'geom',type='box',pos='.20 -.24 .761',size='.065 .065 .001',rgba='.77 .94 .89 1',contype='0',conaffinity='0')
 contact=root.find('contact')
 for robot_part in ['hand','left_finger','right_finger']:
  add(contact,'exclude',body1=robot_part,body2='sample')
  if balance:add(contact,'exclude',body1=robot_part,body2='door')
 eq=root.find('equality')
 add(eq,'weld',name='grasp_assist',body1='hand',body2='sample',active='false',solref='.004 1')
 if balance:add(eq,'weld',name='door_assist',body1='hand',body2='door',active='false',solref='.004 1')
 return ET.tostring(root,encoding='unicode'),target

class TaskPort:
 def __init__(self,task='labutopia-pick',seed=17,video=None,publish=None,realtime=False,control_mode='skills',stop_event=None,fps=20):
  if task not in TASKS:raise ValueError('Unknown task')
  self.implementation_hash=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest();self.task=task;self.spec=TASKS[task];self.video=video;self.publish=publish;self.realtime=realtime
  self.renderer=None;self.writer=None;self.fps=fps;self.control_mode=control_mode;self.stop_event=stop_event;self.reset(seed)
 def reset(self,seed=17):
  if type(seed)is not int or not 0<=seed<=4294967295:raise ValueError('Invalid seed')
  self.close();self.seed=seed;xml,self.target=scene(self.task,seed)
  self.scene_hash=hashlib.sha256(xml.encode()).hexdigest();self.model=mj.MjModel.from_xml_string(xml);self.data=mj.MjData(self.model);self.ikdata=mj.MjData(self.model)
  self.armq=np.array([self.model.joint(f'joint{i}').qposadr[0] for i in range(1,8)])
  self.armv=np.array([self.model.joint(f'joint{i}').dofadr[0] for i in range(1,8)])
  self.home=np.array([0,-.35,0,-2.05,0,1.75,.7854]);self.data.qpos[self.armq]=self.home;self.data.ctrl[:7]=self.home;self.data.ctrl[7]=255
  self.grip=self.model.site('grip').id;self.sample=self.model.body('sample').id
  self.data.qpos[self.model.joint('finger_joint1').qposadr[0]]=.04;self.data.qpos[self.model.joint('finger_joint2').qposadr[0]]=.04
  mj.mj_forward(self.model,self.data)
  self.events=[];self.trail=[];self.first_action_wall_s=None;self.sealed=False;self.submitted_wall_s=None;self.stage=0;self.grasped=False;self.lifted=False;self.tared=False;self.started=time.monotonic();self.started_at=time.time();self.run_id=str(uuid.uuid4());self.last_capture=-1;self.next_capture=0;self.last_publish=-1
  self.metadata={'operator':'unassigned','trial_kind':'development','assistance':'high-level skills; proximity-gated grasp weld','official_skydive':False}
  if self.video:
   import imageio_ffmpeg
   pathlib.Path(self.video).parent.mkdir(parents=True,exist_ok=True)
   self.writer=imageio_ffmpeg.write_frames(str(self.video),(960,640),fps=self.fps,codec='libx264',pix_fmt_out='yuv420p',output_params=['-movflags','+faststart']);self.writer.send(None)
  self.initial=self.data.xpos[self.sample].copy();self.advance(.4);self.initial=self.data.xpos[self.sample].copy();self.clock_start=time.monotonic();self.sim_start=self.data.time
  self.snapshot(force=True);return self.state()
 def render(self,view='main'):
  if self.renderer is None:self.renderer=mj.Renderer(self.model,height=640,width=960)
  camera=mj.MjvCamera();camera.lookat[:]=[.01,-.01,.92];camera.distance=2.05;camera.azimuth=135;camera.elevation=-27
  if view=='top':camera.lookat[:]=[.12,.02,.78];camera.distance=1.36;camera.azimuth=90;camera.elevation=-89
  self.renderer.update_scene(self.data,camera)
  # Visual aids use the actual gripper path and fixed world axes; no object target is supplied.
  scene=self.renderer.scene
  segments=[(a,b,[.13,.82,.73,.85],.003) for a,b in zip(self.trail[:-1],self.trail[1:])]
  origin=np.array([.53,.34,.758])
  for i,color in enumerate([[.95,.34,.30,1],[.25,.78,.47,1],[.28,.57,1,1]]):
   end=origin.copy();end[i]+=.12;segments.append((origin,end,color,.005))
  for a,b,color,width in segments:
   if scene.ngeom>=scene.maxgeom:break
   geom=scene.geoms[scene.ngeom];mj.mjv_initGeom(geom,mj.mjtGeom.mjGEOM_CAPSULE,np.zeros(3),np.zeros(3),np.eye(3).flatten(),np.array(color));mj.mjv_connector(geom,mj.mjtGeom.mjGEOM_CAPSULE,width,np.array(a),np.array(b));scene.ngeom+=1
  return self.renderer.render()
 def snapshot(self,force=False):
  needs_video=self.writer and (force or self.data.time>=self.next_capture-1e-8)
  needs_publish=self.publish and (force or self.data.time-self.last_publish>=.1-1e-8)
  if not needs_video and not needs_publish:return
  frame=self.render()
  if needs_video:self.writer.send(frame.tobytes());self.last_capture=self.data.time;self.next_capture=max(self.next_capture+1/self.fps,self.data.time)
  if needs_publish:
   b=io.BytesIO();Image.fromarray(frame).save(b,format='JPEG',quality=86)
   top=io.BytesIO();Image.fromarray(self.render('top')).resize((480,320)).save(top,format='JPEG',quality=82)
   self.last_publish=self.data.time;self.publish(self.state(),b.getvalue(),top.getvalue())
 def advance(self,seconds):
  for _ in range(max(1,round(seconds/self.model.opt.timestep))):
   self.data.qfrc_applied[self.armv]=self.data.qfrc_bias[self.armv]
   if self.stop_event is not None and self.stop_event.is_set():
    self.data.ctrl[:7]=self.data.qpos[self.armq];self.data.qvel[:]=0;raise ValueError('Motion stopped')
   mj.mj_step(self.model,self.data)
   point=self.data.site_xpos[self.grip].copy()
   if not self.trail or np.linalg.norm(point-self.trail[-1])>.008:self.trail.append(point);self.trail=self.trail[-160:]
   if hasattr(self,'initial'):self.lifted=self.lifted or float(self.data.xpos[self.sample,2]-self.initial[2])>.1
   if self.task=='labimus-balance' and float(self.data.qpos[self.model.joint('tare_joint').qposadr[0]])>.0015:self.tared=True
   self.snapshot()
   if self.realtime and hasattr(self,'clock_start'):
    delay=(self.data.time-self.sim_start)-(time.monotonic()-self.clock_start)
    if delay>.003:time.sleep(min(delay,.01))
 def ik(self,target):
  d=self.ikdata;d.qpos[:]=self.data.qpos
  goalmat=np.diag([1.,-1.,-1.]);jp=np.zeros((3,self.model.nv));jr=np.zeros_like(jp)
  for _ in range(240):
   mj.mj_forward(self.model,d);poserr=np.asarray(target)-d.site_xpos[self.grip]
   rot=d.site_xmat[self.grip].reshape(3,3);roterr=sum(np.cross(rot[:,i],goalmat[:,i]) for i in range(3))*.5
   err=np.r_[poserr,roterr*.6]
   if np.linalg.norm(poserr)<.001 and np.linalg.norm(roterr)<.015:break
   mj.mj_jacSite(self.model,d,jp,jr,self.grip);j=np.vstack([jp[:,self.armv],jr[:,self.armv]*.6]);dq=j.T@np.linalg.solve(j@j.T+.002*np.eye(6),err)
   d.qpos[self.armq]+=np.clip(dq,-.12,.12)
   for i,q in enumerate(self.armq):d.qpos[q]=np.clip(d.qpos[q],*self.model.jnt_range[self.model.joint(f'joint{i+1}').id])
  mj.mj_forward(self.model,d)
  if np.linalg.norm(np.asarray(target)-d.site_xpos[self.grip])>.025:raise ValueError('Target outside the arm workspace')
  return d.qpos[self.armq].copy()
 def move(self,target,duration=1.):
  target=np.asarray(target,dtype=float);start=self.data.site_xpos[self.grip].copy();steps=max(1,round(duration/.04))
  for i in range(steps):
   a=(i+1)/steps;a=a*a*(3-2*a);point=start+(target-start)*a
   self.data.ctrl[:7]=self.ik(point);self.advance(.04)
  self.advance(.15)
  if np.linalg.norm(target-self.data.site_xpos[self.grip])>.035:raise ValueError('Motion blocked. Inspect the scene and reposition the gripper.')
 def set_weld(self,name,body,active):
  i=self.model.equality(name).id
  if active:
   hand=self.model.body('hand').id;rot=self.data.xmat[hand].reshape(3,3);rel=rot.T@(self.data.xpos[body]-self.data.xpos[hand]);inv=self.data.xquat[hand].copy();inv[1:]*=-1;q=np.zeros(4);mj.mju_mulQuat(q,inv,self.data.xquat[body]);self.model.eq_data[i,3:6]=rel;self.model.eq_data[i,6:10]=q
  self.data.eq_active[i]=active
 def checks(self):
  p=self.data.xpos[self.sample];grip=self.data.site_xpos[self.grip];height=float(p[2]-self.initial[2]) if hasattr(self,'initial') else 0
  if self.task=='labutopia-pick':return [{'id':'lift','label':'Bottle lifted >100 mm','passed':height>.1,'value':round(height*1000,2),'unit':'mm','threshold':'>100'}]
  if self.task=='labutopia-transport':
   xy=float(np.linalg.norm(p[:2]-self.target[:2]));dz=abs(float(p[2]-self.initial[2]));clear=float(np.linalg.norm(grip-p))
   return [{'id':'pickup','label':'Pickup completed','passed':self.lifted},{'id':'position','label':'Target error <50 mm','passed':xy<.05,'value':round(xy*1000,2),'unit':'mm'}, {'id':'height','label':'Height error <20 mm','passed':dz<.02,'value':round(dz*1000,2),'unit':'mm'}, {'id':'release','label':'Gripper clear >50 mm','passed':clear>.05 and not self.grasped,'value':round(clear*1000,2),'unit':'mm'}]
  error=float(np.linalg.norm(p[:2]-self.target[:2]));q=float(self.data.qpos[self.model.joint('door_slide').qposadr[0]])
  return [{'id':'open','label':'Balance door opened','passed':self.stage>=1}, {'id':'place','label':'Boat centered ≤15 mm','passed':self.stage>=2 and error<=.015,'value':round(error*1000,2),'unit':'mm'}, {'id':'close','label':'Balance door closed','passed':self.stage>=3 and q<.01}, {'id':'tare','label':'Tare button pressed','passed':self.stage>=4 and self.tared}]
 def state(self):
  checks=self.checks();return {'schema':'skydive-lab.task-port.v1','project':self.spec['project'],'task':self.task,'task_name':self.spec['name'],'implementation':'mujoco-task-port','upstream_native':False,'implementation_sha256':self.implementation_hash,'task_source_revision':'caea61fd7336d79726d92340b6dc3b902051ae34' if self.task=='labimus-balance' else '8df72784265c375a327ffa3f0a0cf8c676f229a7','official_skydive':False,'run_id':self.run_id,'seed':self.seed,'sim_s':round(float(self.data.time),3),'wall_s':round(self.submitted_wall_s if self.submitted_wall_s is not None else time.monotonic()-self.started,3),'actions':len(self.events),'budget':96 if self.control_mode=='direct' else self.spec['budget'],'sealed':self.sealed,'success':all(x['passed'] for x in checks),'checks':checks,'sample_position_m':self.data.xpos[self.sample].round(5).tolist(),'grasped':self.grasped,'stage':self.stage,'history':list(self.events),'metadata':dict(self.metadata),'scene_sha256':self.scene_hash,'mujoco_version':mj.__version__,'control_mode':self.control_mode,'gripper_position_m':self.data.site_xpos[self.grip].round(5).tolist(),'gripper_open':bool(self.data.ctrl[7]>127),'first_action_at_wall_s':self.first_action_wall_s,'active_wall_s':None if self.first_action_wall_s is None else round((self.submitted_wall_s if self.submitted_wall_s is not None else time.monotonic()-self.started)-self.first_action_wall_s,3),'interface_level':'Cartesian direction steps + gripper' if self.control_mode=='direct' else 'high-level robot skills + Cartesian jogs','grasp_model':'proximity-gated weld; not contact-only grasping','goal':self.spec['goal']}
 def action(self,name,step_mm=20):
  if name not in LABELS:raise ValueError('Unknown action')
  if self.sealed:raise ValueError('Run submitted. Start a new run.')
  if self.control_mode=='direct' and name not in ['x_plus','x_minus','y_plus','y_minus','z_plus','z_minus','open_gripper','close_gripper','submit']:raise ValueError('Direct control accepts direction and gripper commands only')
  if type(step_mm) not in [int,float] or step_mm not in [10,20,50]:raise ValueError('Step must be 10, 20 or 50 mm')
  if len(self.events)>=(96 if self.control_mode=='direct' else self.spec['budget']):raise ValueError('Action budget reached')
  if self.first_action_wall_s is None:self.first_action_wall_s=round(time.monotonic()-self.started,4)
  if self.stop_event is not None:self.stop_event.clear()
  started=time.monotonic();before=float(self.data.time);error=None;self.clock_start=time.monotonic();self.sim_start=self.data.time
  try:
   p=self.data.xpos[self.sample].copy();g=self.data.site_xpos[self.grip].copy();offset=.022 if self.task=='labimus-balance' else .013
   grasp=p+np.array([0,0,offset])
   if name=='approach_object':
    self.data.ctrl[7]=255
    if self.task=='labimus-balance':self.move([g[0],g[1],1.14]);self.move([grasp[0],grasp[1],1.14])
    self.move(grasp+[0,0,.16])
   elif name=='descend':self.move(grasp)
   elif name in ['grasp','close_gripper']:
    near=np.linalg.norm(g-grasp)<=.035
    if name=='grasp' and not near:raise ValueError('Gripper is too far from the object')
    self.data.ctrl[7]=0;self.advance(.3)
    if near:self.set_weld('grasp_assist',self.sample,True);self.grasped=True
    self.advance(.2)
   elif name=='lift':
    self.move(g+[0,0,.17]);self.lifted=self.lifted or float(self.data.xpos[self.sample,2]-self.initial[2])>.1
   elif name=='move_target':
    if self.task=='labimus-balance':self.move([p[0],p[1],1.14])
    self.move([self.target[0],self.target[1],1.14 if self.task=='labimus-balance' else max(g[2],self.target[2]+.19)])
   elif name=='lower_target':self.move([self.target[0],self.target[1],self.target[2]+offset])
   elif name in ['release','open_gripper']:
    self.set_weld('grasp_assist',self.sample,False);self.grasped=False;self.data.ctrl[7]=255;self.advance(.6)
    if self.task=='labimus-balance' and self.stage>=1 and np.linalg.norm(self.data.xpos[self.sample,:2]-self.target[:2])<=.015:self.stage=max(self.stage,2)
   elif name=='retreat':self.move(g+[0,0,.18])
   elif name in ['open_door','close_door']:
    if self.task!='labimus-balance':raise ValueError('No balance in this task')
    if self.grasped:raise ValueError('Release the object before operating the door')
    door=self.model.body('door').id;q=float(self.data.qpos[self.model.joint('door_slide').qposadr[0]])
    handle=self.data.xpos[door]+np.array([0,-.012,0]);self.data.ctrl[7]=255
    self.move(handle+[0,-.07,.08]);self.move(handle);self.data.ctrl[7]=0;self.advance(.2);self.set_weld('door_assist',door,True)
    self.move(handle+[.17-q if name=='open_door' else -q,0,0],1.2);self.set_weld('door_assist',door,False);self.data.ctrl[7]=255;self.move([.10,-.43,1.05]);self.advance(.3)
    q=float(self.data.qpos[self.model.joint('door_slide').qposadr[0]])
    if name=='open_door' and q>.13:self.stage=max(self.stage,1)
    if name=='close_door' and q<.01 and self.stage>=2:self.stage=max(self.stage,3)
   elif name=='tare':
    if self.task!='labimus-balance':raise ValueError('No balance in this task')
    self.data.ctrl[7]=0;self.advance(.2);self.move([.14,-.52,.92]);self.move([.14,-.52,.81]);self.advance(.4)
    if self.stage>=3 and self.tared:self.stage=4
    self.move([.14,-.52,.96])
   elif name=='submit':self.sealed=True;self.submitted_wall_s=time.monotonic()-self.started
   else:
    axis='xyz'.index(name[0]);delta=np.zeros(3);delta[axis]=step_mm/1000*(1 if name.endswith('plus') else -1);self.move(g+delta,.2)
  except ValueError as e:error=str(e)
  self.events.append({'action':name,'label':(f'{name[0].upper()} {"+" if name.endswith("plus") else "−"}{step_mm} mm' if name.startswith(('x_','y_','z_')) else LABELS[name]),'step_mm':step_mm if name.startswith(('x_','y_','z_')) else None,'before_sim_s':round(before,3),'after_sim_s':round(float(self.data.time),3),'wall_s':round(time.monotonic()-started,4),'error':error,'checks':self.checks()})
  self.snapshot(force=True)
  return {**self.state(),'feedback':error or 'Action completed'}
 def close(self):
  if self.writer:self.writer.close();self.writer=None
  if self.renderer:self.renderer.close();self.renderer=None

class Worker:
 def __init__(self,task,seed,realtime):
  self.commands=queue.Queue();self.lock=threading.Lock();self.current={};self.frame=b'';self.top_frame=b'';self.stop_event=threading.Event();self.ready=threading.Event();self.task=task;self.seed=seed;self.realtime=realtime;self.error=None
  threading.Thread(target=self.run,daemon=True).start();self.ready.wait(30)
  if self.error:raise RuntimeError(self.error)
  if not self.ready.is_set():raise RuntimeError('Simulation startup timed out')
 def publish(self,state,frame,top_frame):
  with self.lock:self.current=state;self.frame=frame;self.top_frame=top_frame
 def run(self):
  try:lab=TaskPort(self.task,self.seed,publish=self.publish,realtime=self.realtime,stop_event=self.stop_event);self.ready.set()
  except Exception as e:self.error=str(e);self.ready.set();return
  while True:
   command,body,future=self.commands.get()
   try:
    if command=='reset':
     task=body.get('task',lab.task)
     if task not in TASKS:raise ValueError('Unknown task')
     seed=body.get('seed',17);mode=body.get('control_mode','skills')
     if mode not in ['skills','direct']:raise ValueError('Unknown control mode')
     self.stop_event.clear()
     if task!=lab.task:lab.close();lab=TaskPort(task,seed,publish=self.publish,realtime=self.realtime,control_mode=mode,stop_event=self.stop_event)
     else:lab.control_mode=mode;lab.reset(seed)
    elif command=='metadata':
     if lab.events:raise ValueError('Run metadata is locked after the first action')
     meta=body.get('metadata',{})
     if not isinstance(meta,dict):raise ValueError('Invalid metadata')
     for k in ['operator','trial_kind','assistance','client','client_version','service','model']:
      if k in meta:lab.metadata[k]=str(meta[k])[:250]
    else:lab.action(body.get('action'),body.get('step_mm',20))
    lab.snapshot(force=True);future.set_result(lab.state())
   except Exception as e:future.set_exception(e)
 def call(self,cmd,body):
  f=Future();self.commands.put((cmd,body,f));return f.result(timeout=90)

class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,worker,**kw):self.worker=worker;super().__init__(*a,directory=str(ROOT/'dist'),**kw)
 def reply(self,data,status=200,mime='application/json'):
  if not isinstance(data,bytes):data=json.dumps(data).encode()
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_GET(self):
  route=self.path.split('?')[0]
  if route in ['/api/ports/state','/api/ports/export']:
   with self.worker.lock:state=dict(self.worker.current)
   return self.reply(state)
  if route=='/api/ports/frame.jpg':
   with self.worker.lock:frame=self.worker.top_frame if 'view=top' in self.path else self.worker.frame
   return self.reply(frame,200,'image/jpeg')
  if route=='/api/ports/tasks':return self.reply(TASKS)
  super().do_GET()
 def do_POST(self):
  if self.headers.get('Origin') and self.headers['Origin']!='http://'+self.headers.get('Host',''):return self.reply({'error':'Same-origin requests only'},403)
  if self.headers.get_content_type()!='application/json':return self.reply({'error':'JSON required'},415)
  try:
   if self.path=='/api/ports/stop':self.worker.stop_event.set();return self.reply({'stopped':True})
   size=int(self.headers.get('Content-Length','0'))
   if not 0<size<=8192:raise ValueError('Invalid request size')
   body=json.loads(self.rfile.read(size));command=self.path.rsplit('/',1)[-1]
   if self.path not in ['/api/ports/action','/api/ports/reset','/api/ports/metadata']:return self.reply({'error':'Unknown route'},404)
   self.reply(self.worker.call(command,body))
  except Exception as e:self.reply({'error':str(e)},400)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--task',choices=TASKS,default='labutopia-pick');p.add_argument('--seed',type=int,default=17);p.add_argument('--port',type=int,default=8769);p.add_argument('--reference',type=pathlib.Path);p.add_argument('--video',type=pathlib.Path);p.add_argument('--fast',action='store_true');a=p.parse_args()
 if a.reference:
  lab=TaskPort(a.task,a.seed,video=a.video)
  try:
   for action in TASKS[a.task]['reference']:
    s=lab.action(action);print(action,s['success'],s.get('feedback'),flush=True)
   run=lab.state();run['metadata'].update(operator='reference-controller',trial_kind='development',assistance='fixed skill sequence; proximity-gated grasp weld');a.reference.parent.mkdir(parents=True,exist_ok=True);a.reference.write_text(json.dumps(run,indent=2));print(json.dumps({'task':a.task,'success':run['success'],'checks':run['checks']}))
  finally:lab.close()
 else:
  from functools import partial
  worker=Worker(a.task,a.seed,not a.fast);server=ThreadingHTTPServer(('127.0.0.1',a.port),partial(Handler,worker=worker));print(f'Task ports: http://127.0.0.1:{a.port}/robots.html',flush=True);server.serve_forever()
