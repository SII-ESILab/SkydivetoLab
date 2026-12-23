"""Continue only never-started cells after an explicitly reviewed interruption.

The original master, cohort plans, completed attempts and failed cells are
immutable. Default validates a zero-call plan; --run starts only its exact suffix.
"""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

from run_xrd_resource_comparison import ROOT,digest,validate
from build_xrd_resource_comparison import verify_review


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit',type=Path,required=True)
    parser.add_argument('--run',action='store_true')
    for name in ('codex-cli','codex-home','xvfb','xdotool','runtime-lib','ffmpeg'):parser.add_argument('--'+name,type=Path)
    parser.add_argument('--port',type=int,default=9180);parser.add_argument('--display',type=int,default=97)
    args=parser.parse_args();audit=json.loads(args.audit.read_text())
    master_file=ROOT/audit['master_plan'];master=json.loads(master_file.read_text())
    if digest(master_file)!=audit['master_plan_sha256'] or audit.get('whole_trial_retry') is not False:
        raise ValueError('Unreviewed master or retry policy')
    plans={}
    for cohort,sha in master['cohort_plan_sha256'].items():
        file=ROOT/'docs/evaluation'/f'{cohort}.json'
        if digest(file)!=sha:raise ValueError('Frozen cohort plan changed')
        plans[cohort]=json.loads(file.read_text())
    validate(master,plans)
    prefix=audit['preserved_prefix'];remaining=audit['remaining_cells']
    if not prefix or not remaining or [p['cell'] for p in prefix]+remaining!=master['cells']:
        raise ValueError('Continuation must preserve the exact prefix and remaining suffix')
    def matches(cell):
        found=[]
        for file in (ROOT/'evidence/private/api-batch').glob('*/attempt.json'):
            raw=json.loads(file.read_text())
            if raw.get('cohort')==cell['cohort'] and (raw['model_requested'],raw['task_id'],raw['repeat'])==(cell['model'],cell['task'],cell['repeat']):found.append((file.parent,raw))
        return found
    def check_prefix():
        for preserved in prefix:
            found=matches(preserved['cell'])
            if len(found)!=1:raise ValueError('Missing or duplicated preserved cell')
            folder,raw=found[0]
            if (raw['attempt_id']!=preserved['attempt_id'] or raw['status']!=preserved['status'] or raw['outcome']!=preserved['outcome']
                    or digest(folder/'attempt.json')!=preserved['manifest_sha256'] or verify_review(folder,raw)!=preserved['review_sha256']):
                raise ValueError('Previously observed attempt or actual review changed')
    check_prefix()
    if any(matches(cell) for cell in remaining):raise ValueError('Suffix cell already started; no retry allowed')
    if not args.run:
        print(json.dumps({'execution':False,'model_calls':0,'preserved_attempts':len(prefix),'remaining_cells':remaining},indent=2));return
    if any(getattr(args,k) is None for k in ('codex_cli','codex_home','xvfb','xdotool','runtime_lib','ffmpeg')):parser.error('Explicit runtime paths required')
    from run_sciencecua_cli_construction import assert_no_active_trials
    from run_api_trial import check_instrument_service
    assert_no_active_trials();task=next(t for t in json.loads((ROOT/'dist/instruments.json').read_text())['tasks'] if t['id']=='xrd-scan')
    check_instrument_service(args.port,task)
    directory=ROOT/'.local/evaluation';lock=(directory/'xrd-resource-comparison.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    status=directory/(args.audit.stem+'-status.json');child=None;cell=None
    deadline=datetime.datetime.fromisoformat(master['stop_before_utc'].replace('Z','+00:00'))
    def write(phase,**more):
        value={'phase':phase,'pid':os.getpid(),'runner_pid':child.pid if child and child.poll() is None else None,
               'master_plan_sha256':digest(master_file),'continuation_audit_sha256':digest(args.audit),'cell':cell,**more}
        temp=status.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2)+'\n');temp.replace(status)
    def interrupted(signum,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted)
    try:
        for cell in remaining:
            validate(master,plans);check_prefix()
            if any(digest(ROOT/'docs/evaluation'/f'{cohort}.json')!=sha for cohort,sha in master['cohort_plan_sha256'].items()):raise ValueError('Frozen plan changed')
            if matches(cell):raise ValueError('Cell already started')
            plan=plans[cell['cohort']];seconds=(deadline-datetime.datetime.now(datetime.timezone.utc)).total_seconds()
            if seconds<plan['budget_s']+120:write('authorization_deadline');return
            command=[sys.executable,str(ROOT/'scripts/run_api_trial.py'),'--backend','codex-session',
                     '--codex-cli',str(args.codex_cli),'--codex-home',str(args.codex_home),'--xvfb',str(args.xvfb),
                     '--xdotool',str(args.xdotool),'--runtime-lib',str(args.runtime_lib),'--ffmpeg',str(args.ffmpeg),
                     '--display',str(args.display),'--port',str(args.port),'--task',cell['task'],
                     '--model',cell['model'],'--repeat',str(cell['repeat']),'--cohort',cell['cohort'],
                     '--budget',str(plan['budget_s']),'--max-requests',str(plan['max_requests'])]
            if plan['agent_method']=='codex-session-resource-library-v1':command+=['--library-index',str(ROOT/plan['library_file'])]
            print('START '+json.dumps(cell),flush=True);child=subprocess.Popen(command,cwd=ROOT,start_new_session=True);write('running')
            code=child.wait(timeout=min(seconds,plan['budget_s']+120));child=None;found=matches(cell)
            if code or len(found)!=1 or found[0][1]['status']=='infrastructure_error':
                write('stopped_for_diagnosis',runner_exit_code=code,attempt_id=found[0][1]['attempt_id'] if len(found)==1 else None);return
            write('cell_complete',attempt_id=found[0][1]['attempt_id'],outcome=found[0][1]['outcome'])
        write('completed',new_cells=len(remaining))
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
