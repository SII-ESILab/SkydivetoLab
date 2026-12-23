"""Run the pinned upstream ScienceCUA construction stage with local API configuration.

This adapter does not reproduce execution-guided evolution or claim a method
score. Exported skills must be audited and frozen before a separate evaluation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import time

from model_budget_proxy import ModelBudgetGate

from configure_eval_api import load_provider
from run_instrument_trial import stop

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '5abfe956dcc7030556896d21f0c3a26442fb0e4b'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', type=Path, required=True)
    parser.add_argument('--python', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--software', required=True)
    parser.add_argument('--version', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--provider', default='openai')
    parser.add_argument('--reasoning-effort', default='low', choices=['none','low','medium','high','xhigh','max'])
    parser.add_argument('--max-wall', type=int, default=600)
    parser.add_argument('--max-requests', type=int, default=12)
    parser.add_argument('--max-input-bytes', type=int, default=131072)
    parser.add_argument('--max-output-tokens', type=int, default=2048)
    parser.add_argument('--candidates', type=int, default=2)
    parser.add_argument('--execute', action='store_true', help='Actually invoke the configured API; default only prints a plan')
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    revision = subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True).strip()
    if revision != COMMIT: parser.error('ScienceCUA checkout differs from audited revision')
    if not args.input.is_file() or not args.python.is_file(): parser.error('Missing input or Python runtime')
    if not 1 <= args.max_wall <= 1800: parser.error('Invalid wall budget')
    if subprocess.check_output(['git','-C',str(checkout),'status','--porcelain','--untracked-files=no'],text=True).strip():
        parser.error('ScienceCUA tracked source has unreviewed changes')
    if not 1 <= args.max_requests <= 100 or not 1024 <= args.max_input_bytes <= 1048576:
        parser.error('Invalid request budget')
    if not 16 <= args.max_output_tokens <= 16384 or not 1 <= args.candidates <= 24:
        parser.error('Invalid output or candidate budget')
    if not args.execute:
        print(json.dumps({'status':'plan_only_no_api_calls','commit':revision,
              'model':args.model,'max_requests':args.max_requests,
              'max_input_bytes_per_request':args.max_input_bytes,
              'max_output_tokens_per_request':args.max_output_tokens,
              'candidate_limit':args.candidates,'dollar_cap':None,
              'execution_guided_evolution':False,'evaluation_result':None},indent=2))
        return
    result = run_construction(args, load_provider(args.provider))
    print(json.dumps(result,ensure_ascii=False))


def run_construction(args, provider):
    """Provider injection supports an entirely local upstream-runtime rehearsal."""
    checkout = args.checkout.resolve()
    tag = time.strftime('%Y%m%dT%H%M%S',time.gmtime())+'-'+secrets.token_hex(3)
    out = ROOT/'.local/evaluation/sciencecua-construction'/tag
    out.mkdir(parents=True)
    manifest = {'stage':'ScienceCUA Resource-to-Skill construction only','commit':COMMIT,
                'model':args.model,'provider':args.provider,'protocol':provider['protocol'],
                'source_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),
                'reasoning_effort':args.reasoning_effort,'max_wall_s':args.max_wall,'status':'starting',
                'candidate_limit':args.candidates, 'construction_smoke_with_reduced_candidates':True,
                'execution_guided_evolution':False,'evaluation_result':None}
    gate = ModelBudgetGate(provider,args.model,max_requests=args.max_requests,
                           max_input_bytes=args.max_input_bytes,max_output_tokens=args.max_output_tokens)
    base_url = gate.start()
    env = os.environ.copy()
    # The construction process receives no model-provider credentials. The gate
    # is an accounting boundary, not an OS sandbox against malicious child code.
    for name in list(env):
        if name.endswith('_API_KEY') or name in ('PREPROCESS_API_KEY','DEEPSEEK_API_KEY'):
            env.pop(name,None)
    env.update(SCIENCECUA_MODEL_API_KEY=gate.token, PREPROCESS_HTTP_TRACE='0',
               PREPROCESS_API_MAX_ATTEMPTS='1', DSH_API_MAX_RETRIES='0',
               PREPROCESS_SKILL_INDUCTION_CONCURRENCY='1',
               PREPROCESS_MAX_TASK_CANDIDATES=str(args.candidates),
               PREPROCESS_MAX_KNOWLEDGE_CANDIDATES=str(args.candidates))
    manifest['runtime_controls'] = {key:env[key] for key in (
        'PREPROCESS_API_MAX_ATTEMPTS','DSH_API_MAX_RETRIES','PREPROCESS_SKILL_INDUCTION_CONCURRENCY',
        'PREPROCESS_MAX_TASK_CANDIDATES','PREPROCESS_MAX_KNOWLEDGE_CANDIDATES')}
    command = [str(args.python.absolute()),'-m','app.cli','run','--input',str(args.input.resolve()),
               '--software-name',args.software,'--target-version',args.version,'--platform','browser',
               '--ui-locale','English','--api-protocol',provider['protocol'],'--api-base-url',base_url,
               '--api-model',args.model,'--api-key-env','SCIENCECUA_MODEL_API_KEY',
               '--reasoning-effort',args.reasoning_effort,'--data-dir',str(out/'data'),
               '--output-dir',str(out/'output'),'--summary']
    start = time.monotonic()
    process = None
    manifest['transport_budget'] = gate.snapshot()
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    try:
        with (out/'pipeline.log').open('wb') as log:
            process = subprocess.Popen(command,cwd=checkout,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            deadline = start+args.max_wall
            while process.poll() is None:
                if gate.blocked:
                    manifest['status']='transport_stopped'
                    stop(process)
                    break
                remaining = deadline-time.monotonic()
                if remaining <= 0:
                    manifest['status']='wall_budget'
                    stop(process)
                    break
                try:
                    process.wait(timeout=min(0.2,remaining))
                except subprocess.TimeoutExpired:
                    pass
            code = process.returncode
            manifest['exit_code'] = code
            if manifest['status']=='starting':
                manifest['status']='completed' if code==0 else 'pipeline_error'
    except BaseException:
        manifest['status']='interrupted'
        if process is not None: stop(process)
        raise
    finally:
        gate.close()
        manifest['transport_budget'] = gate.snapshot()
        manifest['pipeline_status'] = manifest['status']
        if gate.blocked:
            manifest['status']='transport_stopped'
        manifest['wall_s']=round(time.monotonic()-start,3)
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return {'status':manifest['status'],'path':str(out)}


if __name__ == '__main__': main()
