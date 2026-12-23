"""Bounded, pixel-only browser chemistry evaluation on an owned display.

The policy receives screenshots and action history, never DOM or grader state.
The evaluator watches the existing exported record independently. All artifacts
are private until separately audited; mock integration checks are not results.
"""
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import time
from urllib.parse import urlencode

from configure_eval_api import load_provider
from eval_model_api import ProviderError, infer, parse_action, request_json
from run_instrument_trial import stop
from run_api_trial import screen_ready

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1280, 900
INSTRUCTIONS = '''You operate a scientific browser using only screenshots. Return exactly one JSON
object per turn, no Markdown. Actions: {"action":"click","x":100,"y":200},
{"action":"double_click","x":100,"y":200}, {"action":"move","x":100,"y":200},
{"action":"drag","x":100,"y":200,"to_x":300,"to_y":200},
{"action":"scroll","x":900,"y":600,"direction":"down","steps":3},
{"action":"key","key":"Tab"}, {"action":"type","text":"10"},
{"action":"wait","seconds":1}, {"action":"done"}.
Coordinates are absolute pixels on a 1280x900 screen: 0 <= x,to_x < 1280 and
0 <= y,to_y < 900. Drag holds the left mouse button while moving to to_x,to_y.
Scroll direction is up, down, left or right; steps must be an integer from 1 to
10 (default 3), with each step one mouse-wheel event. Wait seconds must be a
finite number from 0 to 3 (default 1). Typed text is at most 1000 characters and
cannot contain a NUL character. Allowed keys: Tab, Return,
Escape, BackSpace, Delete, Left, Right, Up, Down, Home, End, space, ctrl+a.
Inspect visible feedback before choosing each action. Use only the provided
scientific UI. Do not reset, navigate away, open developer tools or a terminal.
Only use done after submitting through the visible workbench. A claim of success
does not count as submission. If stuck, submit your current progress.'''


def execute(action, tool, env):
    kind = action['action']
    def command(*args):
        subprocess.run([tool, *map(str, args)], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    if kind in ('click', 'double_click', 'move', 'scroll', 'drag'):
        x, y = action.get('x'), action.get('y')
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in (x, y)):
            raise ValueError('Invalid coordinate')
        if not 0 <= x < WIDTH or not 0 <= y < HEIGHT:
            raise ValueError('Coordinate out of bounds')
        if kind == 'scroll' and (action.get('direction') not in ('up', 'down', 'left', 'right') or
                                type(action.get('steps', 3)) is not int or not 1 <= action.get('steps', 3) <= 10):
            raise ValueError('Scroll requires direction up/down/left/right and integer steps 1..10')
        if kind == 'drag':
            end = (action.get('to_x'), action.get('to_y'))
            if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in end):
                raise ValueError('Drag requires finite to_x and to_y')
            if not 0 <= end[0] < WIDTH or not 0 <= end[1] < HEIGHT:
                raise ValueError('Drag target out of bounds')
        # --sync waits for an actual motion event and can hang when the pointer
        # already occupies these coordinates (e.g. repeated scrolling).
        command('mousemove', int(x), int(y))
        if kind == 'click': command('click', '1')
        elif kind == 'double_click': command('click', '--repeat', '2', '--delay', '100', '1')
        elif kind == 'scroll': command('click', '--repeat', action.get('steps', 3), '--delay', '80',
                                       {'up':'4','down':'5','left':'6','right':'7'}[action['direction']])
        elif kind == 'drag':
            command('mousedown', '1')
            try:
                # Interpolate so slider and canvas handlers see held-button motion.
                for step in range(1, 13):
                    command('mousemove', int(x+(end[0]-x)*step/12), int(y+(end[1]-y)*step/12))
                    time.sleep(.015)
            finally:
                command('mouseup', '1')
    elif kind == 'key':
        key = action.get('key')
        if key not in {'Tab', 'Return', 'Escape', 'BackSpace', 'Delete', 'Left', 'Right', 'Up', 'Down', 'Home', 'End', 'space', 'ctrl+a'}:
            raise ValueError('Unsupported key')
        command('key', '--clearmodifiers', key)
    elif kind == 'type':
        text = action.get('text')
        if not isinstance(text, str) or len(text) > 1000 or '\x00' in text:
            raise ValueError('Text must be a string of at most 1000 characters without NUL')
        command('type', '--clearmodifiers', '--delay', '10', '--', text)
    elif kind == 'wait':
        seconds = action.get('seconds', 1)
        if type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 <= seconds <= 3:
            raise ValueError('Wait seconds must be finite and between 0 and 3')
        time.sleep(seconds)
    elif kind != 'done':
        raise ValueError('Unsupported action')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provider', default='openai')
    parser.add_argument('--backend', choices=['api','codex-cli','codex-session'], default='api')
    parser.add_argument('--codex-cli', type=Path)
    parser.add_argument('--codex-home', type=Path)
    parser.add_argument('--model', required=True)
    parser.add_argument('--list-models', action='store_true')
    parser.add_argument('--task', choices=['quantify','dilution','recovery','serial','calibration','serial-flex'])
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--repeat', type=int, default=1)
    parser.add_argument('--budget', type=int, default=180)
    parser.add_argument('--max-requests', type=int, default=40)
    parser.add_argument('--max-output-tokens', type=int, default=512)
    parser.add_argument('--port', type=int, default=8794)
    parser.add_argument('--display', type=int, default=93)
    parser.add_argument('--xvfb', default='Xvfb')
    parser.add_argument('--xdotool', default='xdotool')
    parser.add_argument('--runtime-lib', type=Path)
    parser.add_argument('--ffmpeg')
    parser.add_argument('--guidance', type=Path)
    parser.add_argument('--memory-chars',type=int,default=0,help='Explicit operational-note method; 0 disables it')
    parser.add_argument('--planning-interval',type=int,default=0,help='Separate screenshot planner every N dispatched UI actions; 0 disables it')
    parser.add_argument('--validation-only', action='store_true', help='Infrastructure smoke test; never a model evaluation')
    parser.add_argument('--cohort', default='integration-20261219')
    args = parser.parse_args()
    if not 0<=args.memory_chars<=1200:parser.error('--memory-chars must be 0..1200')
    if args.memory_chars and (args.backend!='codex-session' or args.guidance):
        parser.error('Operational-note condition requires codex-session and no static guidance')
    if not 0<=args.planning_interval<=32:parser.error('--planning-interval must be 0..32')
    if args.planning_interval and (args.backend!='codex-session' or args.guidance or args.memory_chars):
        parser.error('Planning condition requires codex-session, no notes and no static guidance')
    method='screen-json-v2'
    session=None;planner_session=None;planning=None
    if args.backend in ['codex-cli','codex-session']:
        if not args.codex_cli or not args.codex_home:parser.error('Explicit --codex-cli and --codex-home required')
        args.provider='ChatGPT-Codex-CLI'
        provider={'base_url':'Existing ChatGPT login via Codex CLI','protocol':'codex-exec-image',
                  'binary':str(args.codex_cli.resolve()),'codex_home':str(args.codex_home.resolve())}
        if args.backend=='codex-cli':
            method='codex-cli-screen-json-v2'
            from eval_codex_cli import infer_cli
            inference=infer_cli
        else:
            method='codex-session-screen-json-v2';provider['protocol']='codex-app-server-image'
            if args.memory_chars:method='codex-session-screen-memory-json-v1'
            if args.planning_interval:method='codex-session-screen-plan-act-v1'
    else:
        try: provider = load_provider(args.provider)
        except ValueError as error: parser.error(str(error))
        inference=infer
    if args.list_models:
        if args.backend!='api':parser.error('--list-models applies to API providers')
        result = request_json(provider, 'models')
        print(json.dumps(sorted(item['id'] for item in result.get('data', [])), indent=2))
        return
    if not args.task or not args.ffmpeg: parser.error('--task and --ffmpeg required for trials')
    if not 1 <= args.budget <= 900 or not 1 <= args.max_requests <= 200 or args.repeat < 1:
        parser.error('Invalid trial limits')
    if not 0 <= args.seed <= 4294967295:parser.error('Invalid seed')
    task = {'name':{'quantify':'Unknown sample','dilution':'Serial dilution','recovery':'Instrument recovery','serial':'Serial dilution v2','calibration':'Calibrate, then quantify','serial-flex':'Adaptive serial dilution'}[args.task],
            'revision':'browser-serial-flex-v1' if args.task=='serial-flex' else 'browser-calibration-v1' if args.task=='calibration' else 'browser-serial-v2' if args.task=='serial' else 'browser-experiments-v1'}
    if Path(f'/tmp/.X11-unix/X{args.display}').exists(): parser.error('Display already used')
    import socket
    with socket.socket() as reservation:
        try:reservation.bind(('127.0.0.1',args.port))
        except OSError:parser.error('Receiver port already used')
    tag = f'{time.strftime("%Y%m%dT%H%M%S", time.gmtime())}-{args.task}-r{args.repeat}-{secrets.token_hex(3)}'
    out = ROOT/'evidence/private/api-batch'/tag
    out.mkdir(parents=True)
    operator = method+'/' + tag
    prompt = (f'Task: {task["name"]}. Read the visible objective and complete the experiment using its laboratory controls. '
              'The run has already started. Infer any unknown concentration from valid measurements. '
              'Do not change the seed or experiment. Click Finish experiment to submit; use done only after the evaluation is visible.')
    if args.guidance: prompt += '\nProcedural notes:\n' + args.guidance.read_text()
    instructions=INSTRUCTIONS
    memory=''
    if args.memory_chars:
        from screen_memory_policy import memory_instructions,memory_schema,parse_memory_action,with_memory
        instructions+=memory_instructions(args.memory_chars)
    if args.planning_interval:
        from screen_planning_policy import PlanningState,PLANNER_INSTRUCTIONS,plan_schema
        planning=PlanningState(args.planning_interval)
    (out/'prompt.txt').write_text(instructions + '\n\n' + prompt)
    manifest = {'schema': 'skydivetolab.attempt.v1', 'attempt_id': tag, 'task_id': args.task,
                'repeat': args.repeat, 'scene_seed': args.seed, 'operator': operator,
                'model_requested': args.model, 'provider': args.provider,
                'endpoint': provider['base_url'], 'protocol': provider['protocol'],
                'agent_method': method, 'viewport': [WIDTH, HEIGHT],
                'input_driver':'screen-input-v3-drag-bounded',
                'harness_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'task_revision':task.get('revision','original-scope-v1'),
                'trial_kind': 'harness_validation' if args.validation_only else 'agent_trial',
                'cohort':args.cohort,
                'budget_s': args.budget, 'max_requests': args.max_requests,
                'max_output_tokens': args.max_output_tokens if args.backend=='api' else None,
                'reasoning_effort': 'low' if args.backend!='api' else None,
                'conversation_history': 'persistent ephemeral trial' if args.backend=='codex-session' else 'current screenshot and last 16 action/error entries',
                'guidance': 'static-notes' if args.guidance else 'goal-only',
                'guidance_sha256': hashlib.sha256(args.guidance.read_bytes()).hexdigest() if args.guidance else None,
                'prompt_sha256': hashlib.sha256((instructions+'\n\n'+prompt).encode()).hexdigest(),
                'memory_chars':args.memory_chars,
                'memory_scope':'Latest self-authored operational note appended each turn; persistent conversation in both conditions' if args.memory_chars else 'No explicit operational note; persistent conversation retained',
                'human_interventions': 0, 'screen_only': True, 'status': 'starting',
                'started_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                'record': None, 'outcome': None, 'requests': 0}
    if planning:
        manifest.update(planning_interval=args.planning_interval,planner_requests=0,planner_updates=0,
                        worker_requests=0,dispatched_ui_actions=0,
                        conversation_history='Two separate persistent ephemeral conversations per trial: screenshot planner and action worker',
                        policy_backend_sha256=hashlib.sha256((ROOT/'scripts/eval_codex_session.py').read_bytes()).hexdigest(),
                        planning_adapter_sha256=hashlib.sha256((ROOT/'scripts/screen_planning_policy.py').read_bytes()).hexdigest())
        (out/'planner-instructions.txt').write_text(PLANNER_INSTRUCTIONS+'\n')
    def save(): (out/'attempt.json').write_text(json.dumps(manifest, indent=2)+'\n')
    save()
    if args.backend!='api':provider['trace_root']=str(out/'policy-calls')
    if args.backend=='codex-session':
        from eval_codex_session import CodexScreenSession
        session=CodexScreenSession(provider,args.model,response_schema=memory_schema() if args.memory_chars else None);inference=session.infer
        if planning:
            planner_provider={**provider,'trace_root':str(out/'planner-calls')}
            planner_session=CodexScreenSession(planner_provider,args.model,response_schema=plan_schema(),role='planner')
    env = os.environ.copy()
    env.update(DISPLAY=f':{args.display}', XAUTHORITY=str(out/'Xauthority'))
    xenv = env.copy()
    if args.runtime_lib: xenv['LD_LIBRARY_PATH'] = str(args.runtime_lib.resolve())
    subprocess.run(['xauth','-f',env['XAUTHORITY'],'add',env['DISPLAY'],'.',secrets.token_hex(16)],
                   check=True, capture_output=True)
    processes, files, history = [], [], []
    receiver = out/'receiver';receiver.mkdir()
    def find_record():
        file=receiver/'record.json'
        if file.exists():
            try:return json.loads(file.read_text())
            except (ValueError,OSError):pass
    configuration={'task':args.task,'seed':args.seed,'run_id':tag,'port':args.port,
                   'output_dir':str(receiver.resolve()),'metadata':{
                       'operator':operator,'trial_kind':'development' if args.validation_only else 'agent_trial',
                       'assistance':'Visible objective and controls; no procedural notes'+('; built-in OLS fit with intercept and inverse prediction' if args.task=='calibration' else '')+('; model-authored operational note, at most '+str(args.memory_chars)+' characters' if args.memory_chars else '')+('; separate screenshot planner; all planner calls share trial budget' if planning else '')+('; static notes' if args.guidance else ''),
                       'cohort':args.cohort,'model_id':args.model,'agent_method':method}}
    (out/'receiver-config.json').write_text(json.dumps(configuration,indent=2)+'\n')
    def launch(command, log, custom_env=env):
        handle = (out/log).open('wb'); files.append(handle)
        process = subprocess.Popen(command, env=custom_env, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True)
        processes.append(process); return process
    start = time.monotonic()
    try:
        launch([args.xvfb,env['DISPLAY'],'-screen','0',f'{WIDTH}x{HEIGHT}x24','-nolisten','tcp','-auth',env['XAUTHORITY']], 'display.log', xenv)
        for _ in range(40):
            if Path(f'/tmp/.X11-unix/X{args.display}').exists(): break
            time.sleep(.1)
        launch(['node',str(ROOT/'scripts/browser_eval_server.mjs'),str(out/'receiver-config.json')], 'receiver.log')
        import urllib.request
        for _ in range(30):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{args.port}/sandbox.html',timeout=1) as r:
                    if r.status==200:break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('Evaluation receiver did not start')
        page='calibration.html' if args.task=='calibration' else 'sandbox.html'
        url = f'http://127.0.0.1:{args.port}/{page}?' + urlencode({
            'task':args.task,'seed':args.seed,'eval_run':tag,'fresh':'1'})+'#lab'
        launch(['/usr/bin/google-chrome','--user-data-dir='+str(out/'chrome-profile'),
                '--window-size=1280,900','--window-position=0,0','--no-first-run','--disable-sync',
                '--disable-background-networking','--disable-gpu','--kiosk','--app='+url], 'browser.log')
        time.sleep(2)
        # Do not spend model calls on Chrome's initial blank white window. This
        # is an infrastructure check on rendered pixels, not task/grader state.
        for _ in range(24):
            setup=out/'setup.png'
            subprocess.run([args.ffmpeg,'-v','error','-y','-f','x11grab','-video_size','1280x900',
                            '-i',env['DISPLAY']+'.0','-frames:v','1',str(setup)],env=env,
                           check=True,capture_output=True,timeout=10)
            if screen_ready(setup):break
            time.sleep(.5)
        else:raise RuntimeError('Browser did not render the task interface')
        launch([args.ffmpeg,'-v','warning','-y','-f','x11grab','-video_size','1280x900','-framerate','20',
                '-i',env['DISPLAY']+'.0','-an','-c:v','libx264','-preset','veryfast','-crf','20',
                '-pix_fmt','yuv420p','-movflags','+faststart',str(out/'screen.mp4')], 'video.log')
        manifest['status'] = 'running'; save()
        agent_start = time.monotonic()
        for turn in range(args.max_requests):
            remaining = args.budget - (time.monotonic() - agent_start)
            if remaining <= 0: manifest['stop_reason'] = 'wall_budget'; break
            record = find_record()
            if record: break
            shot = out/f'frame-{turn:03}.png'
            subprocess.run([args.ffmpeg,'-v','error','-y','-f','x11grab','-video_size','1280x900',
                            '-i',env['DISPLAY']+'.0','-frames:v','1',str(shot)], env=env,
                           check=True, capture_output=True, timeout=10)
            if turn == 0 and not screen_ready(shot):
                raise RuntimeError('First observation is blank after setup')
            image = 'data:image/png;base64,' + base64.b64encode(shot.read_bytes()).decode()
            current = prompt + '\nRecent action history:\n' + json.dumps(history[-16:])
            if args.memory_chars:current=with_memory(current,memory)
            is_planner=planning is not None and planning.due()
            request_start = time.monotonic()
            manifest['requests'] += 1; save()
            remaining = args.budget - (time.monotonic() - agent_start)
            if remaining<=0:manifest['stop_reason']='wall_budget';break
            if is_planner:
                planning.reserve();manifest['planner_requests']=planning.requests;save()
                response=planner_session.infer(planner_provider,args.model,PLANNER_INSTRUCTIONS,
                    planning.planner_prompt(current),image,args.max_output_tokens,min(40,max(1,remaining)))
            else:
                if planning:
                    current=planning.worker_prompt(current)
                    manifest['worker_requests']+=1;save()
                response = inference(provider,args.model,instructions,current,image,args.max_output_tokens,min(40,max(1,remaining)))
            trace = {'turn':turn,'elapsed_s':round(time.monotonic()-agent_start,3),
                     'request_wall_s':round(time.monotonic()-request_start,3), **response}
            if planning:trace['policy_role']='planner' if is_planner else 'worker'
            if is_planner:
                try:trace['operational_plan_chars']=planning.accept(response['text'])
                except (ValueError,json.JSONDecodeError) as error:
                    trace['planning_error']=type(error).__name__
                manifest['planner_updates']=planning.updates;save()
                with (out/'trace.jsonl').open('a') as handle:handle.write(json.dumps(trace)+'\n')
                # One attempt per checkpoint. An invalid plan retains the previous
                # valid plan; it never becomes an input action or triggers a retry.
                continue
            try:
                if args.memory_chars:action,next_memory=parse_memory_action(response['text'],args.memory_chars)
                else:action=parse_action(response['text'])
                execute(action, args.xdotool, xenv)
                if planning:
                    planning.action_dispatched();manifest['dispatched_ui_actions']=planning.ui_actions;save()
                if args.memory_chars:
                    memory=next_memory
                    trace['operational_note_chars']=len(memory)
                trace['action'] = action
                history.append(action)
            except (ValueError, json.JSONDecodeError) as error:
                trace['action_error'] = type(error).__name__
                history.append({'error':('Invalid JSON object. Return one allowed JSON action.'
                                        if isinstance(error,json.JSONDecodeError) else str(error))})
                action = None
            with (out/'trace.jsonl').open('a') as handle: handle.write(json.dumps(trace)+'\n')
            if action and action['action'] == 'done': manifest['stop_reason'] = 'model_done'; break
            time.sleep(.25)
        else: manifest['stop_reason'] = 'request_budget'
        # Allow the visible Submit operation's asynchronous export to finish.
        time.sleep(.5)
        record = find_record()
        if record:
            record['metadata'].update(model_id=args.model, provider=args.provider, agent_method=method,cohort=args.cohort)
            record['evaluation_notes'] = {k:manifest[k] for k in ['attempt_id','budget_s','guidance','human_interventions','screen_only']}
            if planning:
                record['evaluation_notes'].update({k:manifest[k] for k in ('planning_interval','planner_requests','planner_updates',
                    'worker_requests','dispatched_ui_actions','planning_adapter_sha256','policy_backend_sha256')})
            calls=[]
            for line in (out/'trace.jsonl').read_text().splitlines():
                entry=json.loads(line);usage=entry.get('usage',{})
                calls.append({'latency_s':entry['request_wall_s'],
                    'input_tokens':usage.get('input_tokens',usage.get('prompt_tokens')),
                    'output_tokens':usage.get('output_tokens',usage.get('completion_tokens')),
                    'usage_reported':usage,'model_requested':args.model,'model_returned':entry.get('model_returned')})
            record['telemetry']={'model_calls':calls,'latency_scope':'Full request including CLI startup when applicable'}
            (out/'record.json').write_text(json.dumps(record,indent=2)+'\n')
            manifest.update(status='submitted',outcome=record['result']['success'],record='record.json')
        else: manifest.update(status='unsubmitted',outcome=False)
        manifest['agent_wall_s'] = round(time.monotonic()-agent_start,3)
    except ProviderError as error:
        budget_timeout=(error.kind in ['codex_cli_timeout','request_timeout'] and
                        'agent_start' in locals() and
                        time.monotonic()-agent_start>=args.budget-1)
        manifest.update(status='unsubmitted' if budget_timeout else 'infrastructure_error',
                        outcome=False if budget_timeout else None,error_kind=error.kind,http_status=error.status)
        if budget_timeout:manifest['stop_reason']='wall_budget'
    except Exception as error:
        manifest.update(status='infrastructure_error',outcome=None,error_type=type(error).__name__)
        raise
    finally:
        if session is not None:session.close()
        if planner_session is not None:planner_session.close()
        if 'agent_start' in locals():manifest['agent_wall_s']=round(time.monotonic()-agent_start,3)
        for process in reversed(processes): stop(process)
        for handle in files: handle.close()
        manifest['session_wall_s'] = round(time.monotonic()-start,3); save()
        print(json.dumps({'attempt_id':tag,'status':manifest['status'],'outcome':manifest['outcome'],
                          'path':str(out)}, ensure_ascii=False),flush=True)


if __name__ == '__main__': main()
