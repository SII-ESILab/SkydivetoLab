"""Sequential frozen goal-only / Resource-to-Skill-component comparison.

Default is a zero-call plan. Requires an already running owned local bridge;
never starts a server, retries a whole trial or publishes private artifacts.
"""
import argparse
import datetime
import fcntl
import hashlib
import itertools
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(master, plans):
    if sorted(p['agent_method'] for p in plans.values()) != ['codex-session-resource-library-v1','codex-session-screen-json-v2']:
        raise ValueError('Exactly one goal-only and one library cohort are required')
    identities = [(c['cohort'],c['task'],c['model'],c['repeat']) for c in master['cells']]
    expected = {(cohort,task,model,repeat) for cohort,p in plans.items()
                for model,task,repeat in itertools.product(p['models'],p['tasks'],p['repeats'])}
    if len(identities) != len(set(identities)) or set(identities) != expected or len(identities) != master['planned_cells']:
        raise ValueError('Missing, duplicate or out-of-plan cells')
    for plan in plans.values():
        if (plan['tasks'] != ['xrd-scan'] or plan['budget_s'] != 180 or plan['max_requests'] != 40
                or plan['max_output_tokens'] is not None or plan['reasoning_effort'] != 'low'):
            raise ValueError('Unsupported comparison settings')
        if plan['agent_method'] not in ('codex-session-screen-json-v2','codex-session-resource-library-v1'):
            raise ValueError('Unsupported method')
        for name,sha in plan['implementation_sha256'].items():
            if digest(ROOT/name) != sha: raise ValueError('Frozen implementation changed: '+name)
        if plan['agent_method'] == 'codex-session-resource-library-v1':
            from sciencecua_library import FrozenLibrary
            file = ROOT/plan['library_file']
            if digest(file) != plan['library_file_sha256']: raise ValueError('Frozen library file changed')
            if FrozenLibrary(file).sha256 != plan['library_sha256_by_task']['xrd-scan']:
                raise ValueError('Frozen library content changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,required=True)
    parser.add_argument('--run',action='store_true')
    for name in ('codex-cli','codex-home','xvfb','xdotool','runtime-lib','ffmpeg'):
        parser.add_argument('--'+name,type=Path)
    parser.add_argument('--display',type=int,default=97)
    parser.add_argument('--port',type=int,default=9180)
    args = parser.parse_args();master = json.loads(args.plan.read_text());plans = {}
    for cohort,sha in master['cohort_plan_sha256'].items():
        file = ROOT/'docs/evaluation'/f'{cohort}.json'
        if digest(file) != sha: raise ValueError('Frozen cohort plan changed')
        plans[cohort] = json.loads(file.read_text())
    validate(master,plans)
    if not args.run:
        print(json.dumps({'execution':False,'model_calls':0,'planned_cells':master['planned_cells'],
                          'order':master['cells']},indent=2)); return
    if any(getattr(args,k) is None for k in ('codex_cli','codex_home','xvfb','xdotool','runtime_lib','ffmpeg')):
        parser.error('Explicit existing CLI/home/display-runtime/FFmpeg paths required')
    for name in ('codex_cli','xvfb','xdotool','ffmpeg'):
        if not getattr(args,name).is_file(): parser.error('Missing executable: '+name)
    if not args.codex_home.is_dir() or not args.runtime_lib.is_dir(): parser.error('Missing runtime directory')
    from run_sciencecua_cli_construction import assert_no_active_trials
    assert_no_active_trials()
    from run_api_trial import check_instrument_service
    task = next(t for t in json.loads((ROOT/'dist/instruments.json').read_text())['tasks'] if t['id']=='xrd-scan')
    check_instrument_service(args.port,task)
    directory=ROOT/'.local/evaluation';directory.mkdir(parents=True,exist_ok=True)
    lock=(directory/'xrd-resource-comparison.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    status=directory/'xrd-resource-comparison-status.json';child=None;cell=None
    deadline=datetime.datetime.fromisoformat(master['stop_before_utc'].replace('Z','+00:00'))
    def write(phase,**more):
        value={'study':master['study'],'phase':phase,'pid':os.getpid(),
               'runner_pid':child.pid if child and child.poll() is None else None,
               'cell':cell,'plan_sha256':digest(args.plan),**more}
        temp=status.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2)+'\n');temp.replace(status)
    def matches(item):
        found=[]
        for file in (ROOT/'evidence/private/api-batch').glob('*/attempt.json'):
            value=json.loads(file.read_text())
            if value.get('cohort')==item['cohort'] and (value['task_id'],value['model_requested'],value['repeat'])==(item['task'],item['model'],item['repeat']):
                found.append(value)
        return found
    def interrupted(signum,frame): raise KeyboardInterrupt
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted)
    try:
        for item in master['cells']:
            cell=item;plan=plans[cell['cohort']];validate(master,plans)
            for cohort,sha in master['cohort_plan_sha256'].items():
                if digest(ROOT/'docs/evaluation'/f'{cohort}.json')!=sha:raise ValueError('Frozen plan changed')
            prior=matches(cell)
            if prior:
                if len(prior)==1 and prior[0]['status'] in ('submitted','unsubmitted'): continue
                write('stopped_existing_active_or_infrastructure',attempt_ids=[p['attempt_id'] for p in prior]); return
            remaining=(deadline-datetime.datetime.now(datetime.timezone.utc)).total_seconds()
            if remaining < plan['budget_s']+120:
                write('authorization_deadline'); return
            command=[sys.executable,str(ROOT/'scripts/run_api_trial.py'),'--backend','codex-session',
                     '--codex-cli',str(args.codex_cli),'--codex-home',str(args.codex_home),
                     '--xvfb',str(args.xvfb),'--xdotool',str(args.xdotool),'--runtime-lib',str(args.runtime_lib),
                     '--ffmpeg',str(args.ffmpeg),'--display',str(args.display),'--port',str(args.port),
                     '--task',cell['task'],'--repeat',str(cell['repeat']),'--model',cell['model'],
                     '--budget',str(plan['budget_s']),'--max-requests',str(plan['max_requests']),'--cohort',cell['cohort']]
            if plan['agent_method']=='codex-session-resource-library-v1':
                command += ['--library-index',str(ROOT/plan['library_file'])]
            print('START '+json.dumps(cell),flush=True)
            child=subprocess.Popen(command,cwd=ROOT,start_new_session=True);write('running')
            code=child.wait(timeout=min(remaining,plan['budget_s']+120));child=None;found=matches(cell)
            if code or len(found)!=1 or found[0]['status']=='infrastructure_error':
                write('stopped_for_diagnosis',runner_exit_code=code,attempt_id=found[0]['attempt_id'] if len(found)==1 else None);return
            write('cell_complete',attempt_id=found[0]['attempt_id'],outcome=found[0]['outcome'])
        write('completed',planned_cells=master['planned_cells'])
    except (KeyboardInterrupt,subprocess.TimeoutExpired):
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:child.wait(timeout=45)
            except subprocess.TimeoutExpired:child.terminate();child.wait(timeout=10)
        write('interrupted_or_outer_deadline');raise SystemExit(130)
    except BaseException:
        write('stopped_for_diagnosis');raise
    finally:lock.close()


if __name__=='__main__':main()
