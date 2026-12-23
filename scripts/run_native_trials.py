"""Prospective AutoBio tube-transfer batch on owned displays; explicit runtime/auth paths."""
import argparse,pathlib,subprocess,os,json,signal,time,secrets,sys,urllib.request,imageio_ffmpeg
r=pathlib.Path(__file__).resolve().parents[1];from run_instrument_trial import stop
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--codex-home',type=pathlib.Path,required=True);p.add_argument('--client-launcher',type=pathlib.Path,required=True);p.add_argument('--xvfb',type=pathlib.Path,required=True);p.add_argument('--runtime-lib',type=pathlib.Path);p.add_argument('--display',type=int,default=92);p.add_argument('--port',type=int,default=8792);p.add_argument('--seeds',nargs='+',type=int,default=list(range(101,106)));a=p.parse_args()
runtime=r/'.local/agent-display/runtime';ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
def api(route):
 with urllib.request.urlopen(f'http://127.0.0.1:{a.port}/api/'+route,timeout=15) as q:return json.load(q)
for seed in a.seeds:
 tag=f'tube-transfer-seed{seed}';out=r/'evidence/private/native-batch'/tag;out.mkdir(parents=True,exist_ok=False)
 env=os.environ.copy();env.update(CODEX_HOME=str(a.codex_home.resolve()),DISPLAY=f':{a.display}',XAUTHORITY=str(out/'Xauthority'))
 xenv=env.copy();xenv['LD_LIBRARY_PATH']=str(a.runtime_lib.resolve()) if a.runtime_lib else xenv.get('LD_LIBRARY_PATH','')
 if pathlib.Path(f'/tmp/.X11-unix/X{a.display}').exists():raise RuntimeError('Display already used')
 subprocess.run(['xauth','-f',env['XAUTHORITY'],'add',env['DISPLAY'],'.',secrets.token_hex(16)],check=True,capture_output=True)
 procs=[];logs=[]
 def launch(cmd,name,e=env):
  f=(out/name).open('wb');logs.append(f);p=subprocess.Popen(cmd,env=e,stdout=f,stderr=subprocess.STDOUT,start_new_session=True);procs.append(p);return p
 m={'schema':'skydivetolab.attempt.v1','attempt_id':tag,'task_id':'autobio-tube_transfer','seed':seed,'budget_s':120,'guidance':'goal-only','status':'starting','outcome':None,'human_interventions':0}
 try:
  bridge=launch([str(r/'.venv/bin/python'),str(r/'scripts/autobio_transfer.py'),'--port',str(a.port),'--seed',str(seed)],'bridge.log')
  for _ in range(120):
   try:s=api('state');break
   except Exception:
    if bridge.poll() is not None:raise RuntimeError('Bridge exited')
    time.sleep(.25)
  else:raise RuntimeError('Bridge timeout')
  if s['actions'] or s['sealed'] or s['native_success']:raise RuntimeError('Invalid initial state')
  launch([str(a.xvfb.resolve()),env['DISPLAY'],'-screen','0','1280x900x24','-nolisten','tcp','-auth',env['XAUTHORITY']],'display.log',xenv)
  for _ in range(30):
   if pathlib.Path(f'/tmp/.X11-unix/X{a.display}').exists():break
   time.sleep(.1)
  launch(['/usr/bin/google-chrome','--user-data-dir='+str(out/'profile'),'--window-size=1280,900','--window-position=0,0','--no-first-run','--disable-sync','--disable-background-networking','--disable-gpu','--kiosk',f'--app=http://127.0.0.1:{a.port}/transfer.html?view=focus'],'browser.log')
  time.sleep(2)
  launch([ffmpeg,'-v','warning','-y','-f','x11grab','-video_size','1280x900','-framerate','20','-i',env['DISPLAY']+'.0','-an','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'screen.mp4')],'video.log')
  prompt='Complete the centrifuge tube transfer task using only the visible browser robot controls. Read the goal shown on the page, transfer the tube to the requested slot in the other rack, release it, withdraw the gripper and submit for evaluation. Observe the scene after each action. Do not reset, navigate away, use developer tools, source files, terminals, DOM or APIs. Stop after the submitted task result. If stuck, submit your current progress.'
  (out/'prompt.txt').write_text(prompt)
  start=time.monotonic();client=launch(['python3',str(a.client_launcher.resolve()),'--mode','linux','--transport','rust','--no-mic','--no-overlay','--no-planner','--timeout','120','--prompt',prompt,'--trace',str(out/'trace.jsonl')],'client.log')
  while client.poll() is None and time.monotonic()-start<130:
   s=api('state')
   if s['sealed']:break
   time.sleep(.3)
  record=api('export');record['metadata'].update(operator='Skydive / Freefall 0.4.2 (prospective robot)',trial_kind='agent_trial',service='OpenAI Skydive',client='Freefall',client_version='0.4.2',official_skydive=False,cohort='prospective-20261218',assistance='Original AutoBio expert-derived stepwise object-aware skills; simulator state used by controller')
  record['evaluation_notes']={'attempt_id':tag,'budget_s':120,'screen_only':True,'human_interventions':0,'selection':'Prespecified evaluation seed list; all attempts retained'}
  (out/'record.json').write_text(json.dumps(record,indent=2)+'\n')
  m.update(status='submitted' if record['sealed'] else 'unsubmitted',outcome=record['native_success'] if record['sealed'] else False,record='record.json')
 except Exception as error:m.update(status='infrastructure_error',error_type=type(error).__name__)
 finally:
  for p in reversed(procs):stop(p)
  for f in logs:f.close()
  (out/'attempt.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m),flush=True)
 if m['status']=='infrastructure_error':break
