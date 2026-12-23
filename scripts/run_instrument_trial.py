"""Bounded Skydive instrument trial on an owned Xvfb display.

The evaluator reads only submitted records. The tested agent receives pixels and
ordinary input controls, never DOM, hidden state, or evaluator endpoints.
Client/runtime and authentication are supplied by the operator, not distributed.
Raw traces stay in evidence/private. Every invocation saves an attempt manifest,
including infrastructure failures and trials without a submitted record.
"""
import argparse, hashlib, json, os, pathlib, secrets, signal, subprocess, time
from urllib.parse import urlencode

ROOT = pathlib.Path(__file__).resolve().parents[1]

def stop(process):
    if process is None or process.poll() is not None:
        return
    os.killpg(process.pid, signal.SIGINT)
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)
        try: process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=5)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--task', required=True)
    p.add_argument('--repeat', type=int, default=1)
    p.add_argument('--budget', type=int, default=180)
    p.add_argument('--display', type=int, default=91)
    p.add_argument('--port', type=int, default=8791)
    p.add_argument('--client-launcher', type=pathlib.Path, required=True)
    p.add_argument('--codex-home', type=pathlib.Path, required=True)
    p.add_argument('--xvfb', default='Xvfb')
    p.add_argument('--xauth', default='xauth')
    p.add_argument('--runtime-lib', type=pathlib.Path)
    p.add_argument('--ffmpeg', required=True)
    p.add_argument('--guidance', type=pathlib.Path)
    p.add_argument('--cohort', default='prospective-20261219')
    a = p.parse_args()
    tasks = json.loads((ROOT/'dist/instruments.json').read_text())['tasks']
    task = next((t for t in tasks if t['id']==a.task), None)
    if not task: p.error('Unknown instrument task')
    if not 1 <= a.budget <= 900 or a.repeat < 1: p.error('Invalid budget/repeat')
    if pathlib.Path(f'/tmp/.X11-unix/X{a.display}').exists(): p.error('Display is already in use')
    tag = f'{time.strftime("%Y%m%dT%H%M%S", time.gmtime())}-{a.task}-r{a.repeat}-{secrets.token_hex(3)}'
    out = ROOT/'evidence/private/batch'/tag; out.mkdir(parents=True)
    records = ROOT/'evidence/private/instruments'; records.mkdir(parents=True,exist_ok=True)
    before=set(records.glob('*.json'))
    operator=f'Skydive-Freefall-v0.4.2/{tag}'
    prompt=(f'Complete the scientific instrument task using only the visible browser interface. '
            f'Task: {task["name"]}. {task["brief"]} '
            'Click Start new run to begin. Use the original instrument controls and visible tutorial hints. '
            'When complete, click Submit and check in the outer workbench. '
            'If you cannot finish, submit your current progress. Do not reset, navigate away, '
            'use developer tools, terminals, DOM, files, APIs or hidden state. '
            'Stop once the workbench displays its task checks.')
    if a.guidance: prompt+='\n\nProcedural notes:\n'+a.guidance.read_text()
    (out/'prompt.txt').write_text(prompt)
    manifest={'schema':'skydivetolab.attempt.v1','attempt_id':tag,'task_id':a.task,
              'repeat':a.repeat,'scene_seed':None,'operator':operator,'budget_s':a.budget,'cohort':a.cohort,
              'task_revision':task.get('revision','original-scope-v1'),
              'guidance':'static-notes' if a.guidance else 'goal-only',
              'guidance_sha256':hashlib.sha256(a.guidance.read_bytes()).hexdigest() if a.guidance else None,
              'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),
              'service':'OpenAI Skydive','client':'Freefall','client_version':'0.4.2',
              'model_id':None,'status':'starting','started_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
              'record':None,'outcome':None,'human_interventions':0}
    def save(): (out/'attempt.json').write_text(json.dumps(manifest,indent=2)+'\n')
    save(); env=os.environ.copy();env['CODEX_HOME']=str(a.codex_home.resolve());env['DISPLAY']=f':{a.display}';env['XAUTHORITY']=str(out/'Xauthority')
    xenv=env.copy()
    if a.runtime_lib: xenv['LD_LIBRARY_PATH']=str(a.runtime_lib.resolve())
    # Use a separate authenticated display and clean browser profile for every run.
    subprocess.run([a.xauth,'-f',env['XAUTHORITY'],'add',env['DISPLAY'],'.',secrets.token_hex(16)],check=True,capture_output=True)
    processes=[]; files=[];record=None;client=None
    def launch(cmd,name,custom_env=env):
        log=(out/name).open('wb');files.append(log)
        proc=subprocess.Popen(cmd,env=custom_env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        processes.append(proc);return proc
    start=time.monotonic()
    try:
        launch([a.xvfb,env['DISPLAY'],'-screen','0','1280x900x24','-nolisten','tcp','-auth',env['XAUTHORITY']],'display.log',xenv)
        for _ in range(30):
            if pathlib.Path(f'/tmp/.X11-unix/X{a.display}').exists(): break
            time.sleep(.1)
        url=f'http://127.0.0.1:{a.port}/instruments.html?'+urlencode({'task':a.task,'view':'focus','operator':operator,'kind':'agent_trial','assistance':'Visible upstream tutorial hints'+('; static procedural notes' if a.guidance else '')})
        launch(['/usr/bin/google-chrome','--user-data-dir='+str(out/'chrome-profile'),'--window-size=1280,900','--window-position=0,0','--no-first-run','--disable-sync','--disable-background-networking','--disable-gpu','--kiosk','--app='+url],'browser.log')
        time.sleep(2)
        launch([a.ffmpeg,'-hide_banner','-loglevel','warning','-y','-f','x11grab','-video_size','1280x900','-framerate','20','-i',env['DISPLAY']+'.0','-an','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'screen.mp4')],'video.log')
        client=launch(['/usr/bin/python3',str(a.client_launcher.resolve()),'--mode','linux','--transport','rust','--no-mic','--no-overlay','--no-planner','--timeout',str(a.budget),'--prompt',prompt,'--trace',str(out/'trace.jsonl')],'client.log')
        manifest.update(status='running');save();agent_start=time.monotonic()
        while client.poll() is None and time.monotonic()-agent_start < a.budget+10:
            for file in set(records.glob('*.json'))-before:
                try: candidate=json.loads(file.read_text())
                except (ValueError,OSError): continue
                if candidate.get('metadata',{}).get('operator')==operator:
                    record=candidate;break
            if record: break
            time.sleep(.25)
        if record:
            record['metadata'].update(service='OpenAI Skydive',client='Freefall',client_version='0.4.2',model_id=None,official_skydive=False,cohort=a.cohort)
            record['evaluation_notes']={'attempt_id':tag,'guidance':manifest['guidance'],'budget_s':a.budget,'human_interventions':0,'screen_only':True,'selection':'prospective repeated trial; retain all attempts'}
            (out/'record.json').write_text(json.dumps(record,indent=2)+'\n')
            manifest.update(status='submitted',outcome=record['evaluation']['success'],record='record.json')
        else:
            log=(out/'client.log').read_text(errors='replace').lower()
            access_error=any(x in log for x in ['usage limit','rate limit','quota','insufficient','not entitled','unauthorized','403','401'])
            manifest.update(status='infrastructure_error' if access_error else 'unsubmitted',outcome=None if access_error else False)
        manifest['client_exit_before_cleanup']=client.poll()
    except Exception as error:
        manifest.update(status='infrastructure_error',outcome=None,error_type=type(error).__name__)
        raise
    finally:
        for process in reversed(processes): stop(process)
        for file in files: file.close()
        manifest['session_wall_s']=round(time.monotonic()-start,3);save()
        print(json.dumps({'attempt_id':tag,'status':manifest['status'],'outcome':manifest['outcome'],'path':str(out)},ensure_ascii=False),flush=True)

if __name__=='__main__': main()
