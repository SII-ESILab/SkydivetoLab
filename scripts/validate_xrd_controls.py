"""Run declared XRD grader controls on a separate owned X11 display.

These deterministic input replays are development controls, never agent trials.
The input file contains only previously reviewed pixel actions and timing. No
DOM, success-marking API, fast-forward hook or model endpoint is used.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
from urllib.parse import urlencode

from run_api_trial import execute
from run_instrument_trial import stop

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, required=True)
    p.add_argument('--condition', choices=['change-angle', 'omit-angle', 'lower-bound-noop'], required=True)
    p.add_argument('--display', type=int, default=94)
    p.add_argument('--port', type=int, default=8791)
    p.add_argument('--xvfb', required=True)
    p.add_argument('--xdotool', required=True)
    p.add_argument('--runtime-lib', type=Path, required=True)
    p.add_argument('--ffmpeg', required=True)
    a = p.parse_args()
    if Path(f'/tmp/.X11-unix/X{a.display}').exists(): p.error('Display already in use')
    inputs = json.loads(a.inputs.read_text())
    if inputs['schema'] != 'skydivetolab.xrd-control-inputs.v1': p.error('Invalid input plan')
    tag = time.strftime('%Y%m%dT%H%M%S', time.gmtime())+'-xrd-control-'+a.condition+'-'+secrets.token_hex(3)
    out = ROOT/'evidence/private/api-batch'/tag
    out.mkdir(parents=True)
    manifest = {'control_id':tag, 'condition':a.condition, 'trial_kind':'development',
                'model_invocations':0, 'source_actions':inputs['provenance'],
                'expected':inputs['expected'][a.condition], 'status':'starting',
                'outcome':None, 'record':None}
    env = dict(os.environ, DISPLAY=f':{a.display}', XAUTHORITY=str(out/'Xauthority'))
    for key in ['CODEX_API_KEY','OPENAI_API_KEY']:env.pop(key,None)
    xenv = dict(env, LD_LIBRARY_PATH=str(a.runtime_lib.resolve()))
    subprocess.run(['xauth','-f',env['XAUTHORITY'],'add',env['DISPLAY'],'.',secrets.token_hex(16)], check=True, capture_output=True)
    processes=[];handles=[]
    records = ROOT/'evidence/private/instruments';before=set(records.glob('*.json'))
    def launch(command, name, use_env=env):
        handle=(out/name).open('wb');handles.append(handle)
        child=subprocess.Popen(command,env=use_env,stdout=handle,stderr=subprocess.STDOUT,start_new_session=True)
        processes.append(child);return child
    def screenshot(name):
        subprocess.run([a.ffmpeg,'-v','error','-y','-f','x11grab','-video_size','1280x900',
            '-i',env['DISPLAY']+'.0','-frames:v','1',str(out/name)],env=env,check=True,capture_output=True,timeout=10)
    start=time.monotonic()
    try:
        launch([a.xvfb,env['DISPLAY'],'-screen','0','1280x900x24','-nolisten','tcp','-auth',env['XAUTHORITY']], 'display.log',xenv)
        for _ in range(40):
            if Path(f'/tmp/.X11-unix/X{a.display}').exists():break
            time.sleep(.1)
        url=f'http://127.0.0.1:{a.port}/instruments.html?'+urlencode({'task':'xrd-scan','view':'focus',
            'operator':tag,'kind':'development','assistance':'Scripted normal-UI grader control; recorded pixel-action replay'})
        launch(['/usr/bin/google-chrome','--user-data-dir='+str(out/'chrome-profile'),'--window-size=1280,900',
                '--window-position=0,0','--no-first-run','--disable-sync','--disable-background-networking',
                '--disable-gpu','--kiosk','--app='+url], 'browser.log')
        time.sleep(4)
        screenshot('setup.png')
        launch([a.ffmpeg,'-v','warning','-y','-f','x11grab','-video_size','1280x900','-framerate','20',
                '-i',env['DISPLAY']+'.0','-an','-c:v','libx264','-preset','veryfast','-crf','20',
                '-pix_fmt','yuv420p','-movflags','+faststart',str(out/'screen.mp4')], 'video.log')
        manifest['status']='running'
        for i, entry in enumerate(inputs['actions']):
            time.sleep(entry['delay_before_s'])
            execute(entry['action'], a.xdotool, xenv)
            if i==16:
                if a.condition!='omit-angle':
                    execute({'action':'click','x':230,'y':529 if a.condition=='change-angle' else 540}, a.xdotool,xenv)
                    time.sleep(.5)
                screenshot('angle-control.png')
            with (out/'inputs.jsonl').open('a') as f:f.write(json.dumps({'index':i,'action':entry['action'],'at_s':time.monotonic()-start})+'\n')
        time.sleep(1);screenshot('final.png')
        for file in set(records.glob('*.json'))-before:
            record=json.loads(file.read_text())
            if record.get('metadata',{}).get('operator')==tag:
                record['evaluation_notes']={'control_id':tag,'selection':'Prespecified deterministic development control; not an agent evaluation',
                    'condition':a.condition,'model_invocations':0,'controller_provenance':inputs['provenance']}
                (out/'record.json').write_text(json.dumps(record,indent=2)+'\n')
                manifest.update(status='submitted',record='record.json',outcome=record['evaluation']['success'])
                break
        else:manifest['status']='control_did_not_submit'
    except Exception as error:
        manifest.update(status='infrastructure_error',error_type=type(error).__name__)
        raise
    finally:
        for process in reversed(processes):stop(process)
        for handle in handles:handle.close()
        manifest['wall_s']=round(time.monotonic()-start,3)
        (out/'control.json').write_text(json.dumps(manifest,indent=2)+'\n')
        print(json.dumps(manifest),flush=True)


if __name__=='__main__':main()
