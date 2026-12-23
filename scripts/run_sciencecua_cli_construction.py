"""Run pinned Resource-to-Skill construction through an experimental CLI relay.

Defaults to a zero-call plan. Actual --execute uses the supplied existing
official login, without copying authentication. This adaptation has no hard
generation-token/dollar cap and is not the full ScienceCUA method.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import time

from run_instrument_trial import stop
from run_sciencecua_construction import COMMIT
from sciencecua_cli_transport import CliFunctionRelay

ROOT=Path(__file__).resolve().parents[1]


def validate_checkout(checkout):
    revision=subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True).strip()
    dirty=subprocess.check_output(['git','-C',str(checkout),'status','--porcelain','--untracked-files=no'],text=True).strip()
    if revision!=COMMIT or dirty:
        raise ValueError('Pinned upstream tracked source must be unchanged')
    return revision


def assert_no_active_trials():
    for path in (ROOT/'.local/evaluation').glob('*status.json'):
        state=json.loads(path.read_text())
        if state.get('phase')!='running' or type(state.get('pid')) is not int:
            continue
        try:
            os.kill(state['pid'],0)
        except ProcessLookupError:
            continue
        raise ValueError('A trial queue is active; do not overlap construction with timing experiments')


def run_cli_construction(args, *, backend=None, fixture=False):
    if backend is not None and not fixture:
        raise ValueError('Injected backend must remain a synthetic fixture')
    if not fixture:
        assert_no_active_trials()
    validate_checkout(args.checkout)
    directory=ROOT/'.local/evaluation';directory.mkdir(parents=True,exist_ok=True)
    lock=(directory/'sciencecua-cli-construction.lock').open('w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    tag=time.strftime('%Y%m%dT%H%M%S',time.gmtime())+'-'+secrets.token_hex(3)
    out=directory/'sciencecua-cli-construction'/tag;out.mkdir(parents=True)
    provider={'binary':str(args.codex_cli),'codex_home':str(args.codex_home),'trace_root':str(out/'private-cli')}
    relay=CliFunctionRelay(provider,args.model,max_requests=args.max_requests,max_input_bytes=args.max_input_bytes,
        max_return_chars=args.max_return_chars,max_wall_s=args.max_wall,timeout=args.request_timeout,
        backend=backend,fixture=fixture)
    base_url=relay.start()
    manifest={'stage':'ScienceCUA Resource-to-Skill construction only','commit':COMMIT,
        'construction_transport':'official-cli-structured-text-function-adaptation',
        'synthetic_fixture':fixture,'model':args.model,'provider':'supplied official CLI existing login',
        'internal_model_identity_verified':False,'source_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),
        'candidate_limit':args.candidates,'construction_smoke_with_reduced_candidates':True,
        'execution_guided_evolution':False,'full_method_reproduction':False,'evaluation_result':None,
        'generation_output_cap':None,'dollar_cap':None,'reasoning_effort':'low','status':'starting',
        'inference_semantics':'Full upstream message/tool history serialized as task data into one fresh ephemeral text-only CLI conversation per HTTP request; structured function proposals are returned, never executed by relay.',
        'compatibility_limits':['Text-only; no image/file inputs','One function proposal per request; upstream validates its arguments',
            'SSE buffered until CLI reply completes','Requested sampling/token limits recorded but not enforced by CLI',
            'Returned-character limit rejects only after generation; it cannot bound already generated tokens',
            'No native CLI tools or copied authentication; pinned upstream application is trusted code, not OS-sandboxed by this relay']}
    manifest['implementation_sha256']={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
        ['scripts/run_sciencecua_cli_construction.py','scripts/sciencecua_cli_transport.py',
         'scripts/eval_codex_session.py','scripts/run_instrument_trial.py']}
    manifest['cli_binary_sha256']=None if fixture else hashlib.sha256(args.codex_cli.read_bytes()).hexdigest()
    env=os.environ.copy()
    for name in list(env):
        if name.endswith('_API_KEY'):
            env.pop(name,None)
    env.update(SCIENCECUA_MODEL_API_KEY=relay.token,PREPROCESS_HTTP_TRACE='0',PREPROCESS_API_MAX_ATTEMPTS='1',
        DSH_API_MAX_RETRIES='0',PREPROCESS_SKILL_INDUCTION_CONCURRENCY='1',
        PREPROCESS_MAX_TASK_CANDIDATES=str(args.candidates),PREPROCESS_MAX_KNOWLEDGE_CANDIDATES=str(args.candidates))
    manifest['runtime_controls']={k:env[k] for k in ['PREPROCESS_API_MAX_ATTEMPTS','DSH_API_MAX_RETRIES',
        'PREPROCESS_SKILL_INDUCTION_CONCURRENCY','PREPROCESS_MAX_TASK_CANDIDATES','PREPROCESS_MAX_KNOWLEDGE_CANDIDATES']}
    command=[str(args.python.absolute()),'-m','app.cli','run','--input',str(args.input.resolve()),
        '--software-name',args.software,'--target-version',args.version,'--platform','browser','--ui-locale','English',
        '--api-protocol','chat_completions','--api-base-url',base_url,'--api-model',args.model,
        '--api-key-env','SCIENCECUA_MODEL_API_KEY','--reasoning-effort','low',
        '--data-dir',str(out/'data'),'--output-dir',str(out/'output'),'--summary']
    manifest['transport_budget']=relay.snapshot()
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    process=None;started=time.monotonic()
    try:
        with (out/'pipeline.log').open('wb') as log:
            process=subprocess.Popen(command,cwd=args.checkout.resolve(),env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            deadline=started+args.max_wall
            while process.poll() is None:
                if relay.blocked:
                    manifest['status']='transport_stopped';stop(process);break
                if time.monotonic()>=deadline:
                    manifest['status']='wall_budget';stop(process);break
                try:
                    process.wait(timeout=.2)
                except subprocess.TimeoutExpired:
                    pass
            manifest['exit_code']=process.returncode
            if manifest['status']=='starting':
                manifest['status']='completed' if process.returncode==0 else 'pipeline_error'
    except BaseException:
        manifest['status']='interrupted'
        if process is not None:
            stop(process)
        raise
    finally:
        relay.close();manifest['transport_budget']=relay.snapshot()
        manifest['pipeline_status']=manifest['status']
        if relay.blocked:
            manifest['status']='transport_stopped'
        manifest['wall_s']=round(time.monotonic()-started,3)
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');lock.close()
    return {'status':manifest['status'],'synthetic_fixture':fixture,'path':str(out)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('checkout','python','input','codex-cli','codex-home'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('software','version','model'):
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--max-wall',type=int,default=900)
    parser.add_argument('--request-timeout',type=int,default=90)
    parser.add_argument('--max-requests',type=int,default=12)
    parser.add_argument('--max-input-bytes',type=int,default=131072)
    parser.add_argument('--max-return-chars',type=int,default=16384)
    parser.add_argument('--candidates',type=int,default=2)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if not args.checkout.is_dir() or not args.codex_home.is_dir() or any(not getattr(args,n).is_file() for n in ('python','input','codex_cli')):
        parser.error('Missing explicitly supplied runtime, source or CLI paths')
    try:
        revision=validate_checkout(args.checkout)
    except ValueError as error:
        parser.error(str(error))
    if not 1<=args.candidates<=24:
        parser.error('Invalid candidate budget')
    CliFunctionRelay({},args.model,max_requests=args.max_requests,max_input_bytes=args.max_input_bytes,
        max_return_chars=args.max_return_chars,max_wall_s=args.max_wall,timeout=args.request_timeout)
    if not args.execute:
        print(json.dumps({'status':'plan_only_no_model_calls','commit':revision,'model_requested':args.model,
            'transport':'experimental official-CLI text/function adaptation','max_requests':args.max_requests,
            'max_wall_s':args.max_wall,'max_return_chars_after_generation':args.max_return_chars,
            'hard_generation_token_cap':None,'dollar_cap':None,'execution_guided_evolution':False,
            'live_compatibility_verified':False,'evaluation_result':None},indent=2));return
    print(json.dumps(run_cli_construction(args)))


if __name__=='__main__':main()
