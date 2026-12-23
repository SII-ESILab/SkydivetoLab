"""Continue untouched cells after an explicit, hash-bound infrastructure audit.

Default: print the plan without inference. --run uses the existing authorized
official CLI login in place; no credentials are read, copied or exported here.
Stops on infrastructure/duplicate/active cells; never retries whole trials.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import itertools
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,default=ROOT/'docs/evaluation/serial-flex-planning-cli-20261219-v1.json')
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--audit',type=Path,required=True)
    parser.add_argument('--codex-cli',type=Path);parser.add_argument('--codex-home',type=Path)
    parser.add_argument('--xvfb',type=Path);parser.add_argument('--xdotool',type=Path)
    parser.add_argument('--runtime-lib',type=Path);parser.add_argument('--ffmpeg',type=Path)
    parser.add_argument('--display',type=int,default=96);parser.add_argument('--base-port',type=int,default=9000)
    args=parser.parse_args();master=json.loads(args.plan.read_text());plans={}
    audit=json.loads(args.audit.read_text())
    if (audit.get('master_plan_sha256')!=digest(args.plan) or audit.get('allow_remaining_unattempted_only') is not True or
            audit.get('no_whole_trial_retries') is not True or audit.get('continuation_script_sha256')!=digest(Path(__file__))):
        raise ValueError('Invalid continuation audit binding')
    prior_rows=audit.get('prior_attempts',[])
    if not prior_rows or len(prior_rows)>=len(master['cells']):raise ValueError('Invalid audited prefix')
    approved=set()
    for item,cell in zip(prior_rows,master['cells']):
        if item['cell']!=cell:raise ValueError('Audit does not cover the exact execution prefix')
        attempt=ROOT/'evidence/private/api-batch'/item['attempt_id']/'attempt.json'
        if not attempt.is_file() or digest(attempt)!=item['manifest_sha256']:raise ValueError('Stale audited attempt')
        raw=json.loads(attempt.read_text())
        if (raw.get('cohort'),raw.get('task_id'),raw.get('model_requested'),raw.get('scene_seed'))!=(cell['cohort'],cell['task'],cell['model'],cell['seed']):
            raise ValueError('Audited attempt identity mismatch')
        if raw['status']!=item['status'] or raw['status'] not in ('submitted','unsubmitted','infrastructure_error'):
            raise ValueError('Audit includes unfinished or changed attempt')
        if raw['status']=='infrastructure_error':
            if raw['outcome'] is not None or item.get('outcome_remains_unknown') is not True:raise ValueError('Invented infrastructure outcome')
            approved.add(raw['attempt_id'])
    if not approved:raise ValueError('No infrastructure stop to resume after')
    for cohort,sha in master['cohort_plan_sha256'].items():
        file=ROOT/'docs/evaluation'/f'{cohort}.json'
        if digest(file)!=sha:raise ValueError('Cohort plan differs from frozen master')
        plans[cohort]=json.loads(file.read_text())
    if not args.run:
        print(json.dumps({'execution':False,'model_calls':0,'planned_cells':master['planned_cells'],'order':master['cells']},indent=2));return
    if any(getattr(args,k) is None for k in ['codex_cli','codex_home','xvfb','xdotool','runtime_lib','ffmpeg']):
        parser.error('Explicit CLI/home/display-driver/FFmpeg paths are required for --run')
    if any(not getattr(args,k).is_file() for k in ['codex_cli','xvfb','xdotool','ffmpeg']):parser.error('Missing CLI/display-driver/FFmpeg executable')
    if not args.codex_home.is_dir() or not args.runtime_lib.is_dir():parser.error('Missing existing CLI home or display runtime')
    if not 1<=args.display<=200 or not 1024<=args.base_port<=65535-len(master['cells']):parser.error('Invalid display/port range')
    directory=ROOT/'.local/evaluation';directory.mkdir(parents=True,exist_ok=True)
    lock=(directory/'serial-flex-planning-queue.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    status=directory/'serial-flex-planning-continuation-3-status.json';child=None;cell=None
    def write(phase,**more):
        data={'study':master['study'],'phase':phase,'pid':os.getpid(),
              'runner_pid':child.pid if child and child.poll() is None else None,
              'cell':cell,'plan_sha256':digest(args.plan),'continuation_audit_sha256':digest(args.audit),'continuation_script_sha256':digest(Path(__file__)),**more}
        temp=status.with_suffix('.tmp');temp.write_text(json.dumps(data,indent=2)+'\n');temp.replace(status)
    def matches(item):
        found=[]
        for file in (ROOT/'evidence/private/api-batch').glob('*/attempt.json'):
            a=json.loads(file.read_text())
            if a.get('cohort')==item['cohort'] and (a['task_id'],a['model_requested'],a['scene_seed'])==(item['task'],item['model'],item['seed']):found.append(a)
        return found
    def interrupted(signum,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted)
    try:
        # Refuse a malformed or duplicate plan before any policy request.
        identities=[(c['cohort'],c['task'],c['model'],c['seed']) for c in master['cells']]
        expected={(cohort,task,model,seed) for cohort,plan in plans.items() for task,model,seed in itertools.product(plan['tasks'],plan['models'],plan['seeds'])}
        if set(identities)!=expected or len(identities)!=master['planned_cells'] or len(identities)!=len(expected):
            raise ValueError('Invalid master cells')
        for i,item in enumerate(master['cells']):
            cell=item;plan=plans[cell['cohort']]
            if digest(ROOT/'docs/evaluation'/f"{cell['cohort']}.json")!=master['cohort_plan_sha256'][cell['cohort']]:raise ValueError('Frozen plan changed')
            for name,sha in plan['implementation_sha256'].items():
                if digest(ROOT/name)!=sha:raise ValueError('Frozen implementation changed: '+name)
            if cell['task'] not in plan['tasks'] or cell['model'] not in plan['models'] or cell['seed'] not in plan['seeds']:
                raise ValueError('Master cell outside cohort')
            prior=matches(cell)
            if prior:
                if len(prior)==1 and prior[0]['status'] in ('submitted','unsubmitted'):continue
                if len(prior)==1 and prior[0]['status']=='infrastructure_error' and prior[0]['attempt_id'] in approved:continue
                write('stopped_existing_active_or_infrastructure',attempt_ids=[p['attempt_id'] for p in prior]);return
            command=[sys.executable,str(ROOT/'scripts/run_browser_trial.py'),'--backend','codex-session',
                '--codex-cli',str(args.codex_cli),'--codex-home',str(args.codex_home),
                '--xvfb',str(args.xvfb),'--xdotool',str(args.xdotool),'--runtime-lib',str(args.runtime_lib),
                '--ffmpeg',str(args.ffmpeg),'--budget',str(plan['budget_s']),'--max-requests',str(plan['max_requests']),
                '--planning-interval',str(plan['planning_interval']),'--cohort',cell['cohort'],'--display',str(args.display),
                '--port',str(args.base_port+i),'--task',cell['task'],'--seed',str(cell['seed']),
                '--repeat',str(plan['seeds'].index(cell['seed'])+1),'--model',cell['model']]
            print('START '+json.dumps(cell),flush=True)
            child=subprocess.Popen(command,cwd=ROOT,start_new_session=True);write('running')
            code=child.wait();child=None;found=matches(cell)
            if len(found)!=1 or code or found[0]['status']=='infrastructure_error':
                write('stopped_for_diagnosis',runner_exit_code=code,attempt_id=found[0]['attempt_id'] if len(found)==1 else None);return
            write('cell_complete',attempt_id=found[0]['attempt_id'],outcome=found[0]['outcome'])
        write('completed',planned_cells=master['planned_cells'])
    except KeyboardInterrupt:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:child.wait(timeout=20)
            except subprocess.TimeoutExpired:child.terminate();child.wait(timeout=10)
        write('interrupted_by_operator')
        raise SystemExit(130)
    except BaseException:
        write('stopped_for_diagnosis');raise
    finally:lock.close()


if __name__=='__main__':main()
