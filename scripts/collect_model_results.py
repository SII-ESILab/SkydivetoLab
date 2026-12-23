"""Audit a frozen model matrix; publish only explicit, complete attempt coverage.

Only whitelisted manifest fields, reviewed instrument records and numerical call
telemetry are exported. Screenshots, policy text, raw server events, account data,
credentials and browser profiles remain private. Infrastructure outcomes are null.
"""
import argparse
from collections import defaultdict
import hashlib
import itertools
import json
from pathlib import Path
import re
import statistics

from build_research import wilson

ROOT=Path(__file__).resolve().parents[1]


def median(values):
    return statistics.median(values) if values else None


def collect(cohort,closure=None):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',cohort):raise ValueError('Invalid cohort')
    plan=json.loads((ROOT/'docs/evaluation'/f'{cohort}.json').read_text())
    expected=set(itertools.product(plan['models'],plan['tasks'],plan['repeats']))
    attempts=[];records={};seen=set();running=[]
    for file in sorted((ROOT/'evidence/private/api-batch').glob('*/attempt.json')):
        raw=json.loads(file.read_text())
        if raw.get('cohort')!=cohort:continue
        cell=(raw['model_requested'],raw['task_id'],raw['repeat'])
        if cell not in expected:raise ValueError('Attempt outside frozen matrix')
        if cell in seen:raise ValueError('Repeated matrix cell requires explicit audit')
        seen.add(cell)
        if raw['status'] in ['starting','running']:running.append(raw['attempt_id']);continue
        if raw.get('trial_kind')!='agent_trial':raise ValueError('Non-evaluation attempt in matrix')
        if raw.get('harness_sha256')!=plan['implementation_sha256']['scripts/run_api_trial.py']:
            raise ValueError('Runner differs from frozen implementation')
        if plan.get('require_service_preflight') and raw.get('requests',0)>0:
            ready=raw.get('service_preflight',{})
            if (ready.get('status')!='ready' or ready.get('catalog_sha256')!=plan.get('catalog_sha256')
                    or ready.get('frontend_assets_match') is not True
                    or ready.get('original_instrument_page_available') is not True):
                raise ValueError('Model requests made without matching service readiness')
        for key in ['budget_s','max_requests','max_output_tokens','reasoning_effort','input_driver','viewport','agent_method']:
            if key in plan and raw.get(key)!=plan[key]:
                raise ValueError('Attempt differs from frozen setting: '+key)
        expected_notes=plan.get('guidance_sha256_by_task',{}).get(raw['task_id'])
        if expected_notes and (raw.get('guidance')!='static-notes' or raw.get('guidance_sha256')!=expected_notes):
            raise ValueError('Attempt differs from frozen guidance')
        is_library=raw.get('agent_method')=='codex-session-resource-library-v1'
        expected_library=plan.get('library_sha256_by_task',{}).get(raw['task_id'])
        if is_library or expected_library:
            if (not is_library or plan.get('agent_method')!=raw['agent_method'] or
                    not isinstance(expected_library,str) or not re.fullmatch('[a-f0-9]{64}',expected_library) or
                    raw.get('library_sha256')!=expected_library or raw.get('guidance')!='resource-to-skill-query'):
                raise ValueError('Library method requires a separately frozen library comparison')
            for field,source in [('library_adapter_sha256','scripts/sciencecua_library.py'),
                                 ('policy_backend_sha256','scripts/eval_codex_session.py')]:
                expected_hash=plan['implementation_sha256'].get(source)
                if not expected_hash or raw.get(field)!=expected_hash:
                    raise ValueError('Library adapter/backend differs from frozen implementation')
            if (raw.get('library_kind')!='upstream_constructed' or raw.get('screen_only') is not False or
                    raw.get('observation_channels')!=['screenshots','frozen_documentation_lookup'] or
                    raw.get('execution_guided_evolution') is not False or raw.get('full_sciencecua_reproduction') is not False or
                    type(raw.get('library_lookups')) is not int or not 0<=raw['library_lookups']<=12):
                raise ValueError('Invalid library provenance or lookup budget')
        row={k:raw.get(k) for k in ['attempt_id','task_id','repeat','model_requested','provider',
             'agent_method','cohort','task_revision','budget_s','max_requests','max_output_tokens',
             'reasoning_effort','conversation_history','input_driver','status','outcome','requests',
             'agent_wall_s','session_wall_s','stop_reason','error_kind','http_status',
             'guidance','guidance_sha256','prompt_sha256','human_interventions','screen_only']}
        if is_library:
            row.update({k:raw[k] for k in ['library_sha256','library_lookups','library_kind','library_adapter_sha256',
                       'policy_backend_sha256','observation_channels','execution_guided_evolution','full_sciencecua_reproduction']})
        if plan.get('require_service_preflight'):
            row['service_preflight']=raw.get('service_preflight')
        if raw['status']=='infrastructure_error':
            if raw['outcome'] is not None:raise ValueError('Infrastructure failure has invented outcome')
        elif raw['status'] not in ['submitted','unsubmitted'] or type(raw['outcome']) is not bool:
            raise ValueError('Unsupported completed attempt status')
        trace=file.parent/'trace.jsonl'
        calls=[json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
        row['completed_policy_calls']=len(calls)
        row['invalid_action_responses']=sum('action_error' in c for c in calls)
        row['median_completed_call_s']=median([c['request_wall_s'] for c in calls])
        for label in ['input','output']:
            observed=[c.get('usage',{}).get(label+'_tokens') for c in calls]
            values=[v for v in observed if type(v) is int and v>=0]
            row['reported_'+label+'_tokens']=sum(values) if values else None
            row[label+'_usage_reported_calls']=len(values)
        row['usage_complete']=len(calls)==raw['requests'] and all(
            c.get('usage',{}).get('input_tokens') is not None and c.get('usage',{}).get('output_tokens') is not None for c in calls)
        row['record_url']=None;row['submitted_wall_s']=None;row['check_fraction']=None
        if raw.get('record'):
            if raw['record']!='record.json':raise ValueError('Unexpected record filename')
            record=json.loads((file.parent/'record.json').read_text())
            if record['task_id']!=raw['task_id'] or record['evaluation']['success']!=raw['outcome']:
                raise ValueError('Record and manifest disagree')
            record['metadata']['operator']=raw['agent_method']+' / '+raw['model_requested']
            if raw.get('guidance')=='static-notes':record['metadata']['operator']+=' / static-notes'
            if is_library:record['metadata']['operator']+=' / resource-library'
            name='model-'+raw['attempt_id']+'.json';encoded=json.dumps(record,indent=2,ensure_ascii=False)+'\n'
            records[name]=encoded;row['record_url']='./records/'+name
            row['record_sha256']=hashlib.sha256(encoded.encode()).hexdigest()
            row['submitted_wall_s']=record['wall_s']
            row['check_fraction']=len(record['evaluation']['passed'])/len(record['evaluation']['required'])
        attempts.append(row)
    groups=defaultdict(list)
    for row in attempts:groups[(row['model_requested'],row['task_id'],row['agent_method'])].append(row)
    summaries=[]
    for (model,task,method),rows in groups.items():
        valid=[r for r in rows if r['status']!='infrastructure_error'];k=sum(r['outcome'] is True for r in valid);n=len(valid)
        summaries.append({'model_requested':model,'task_id':task,'agent_method':method,
            'attempted_cells':len(rows),'scored_attempts':n,'successes':k,
            'infrastructure_errors':len(rows)-n,'success_rate':k/n if n else None,'wilson95':wilson(k,n),
            'median_submitted_wall_s':median([r['submitted_wall_s'] for r in valid if r['submitted_wall_s'] is not None]),
            'submitted_time_n':sum(r['submitted_wall_s'] is not None for r in valid),
            'mean_submitted_check_fraction':statistics.mean([r['check_fraction'] for r in valid if r['check_fraction'] is not None]) if any(r['check_fraction'] is not None for r in valid) else None,
            'median_observed_agent_wall_s':median([r['agent_wall_s'] for r in valid if r['agent_wall_s'] is not None])})
    data={'schema':'skydivetolab.model-comparison.v1','cohort':cohort,'planned_cells':len(expected),
        'completed_cells':len(attempts),'running_attempts':running,'not_started_cells':len(expected-seen),
        'complete':len(attempts)==len(expected) and not running,'attempts':attempts,'groups':summaries,
        'limitations':['Requested CLI model IDs are not independently verified internal model identities.',
            'Persistent CLI method is distinct from an API backbone comparison; output-token limit is not enforced.',
            'Completed policy calls do not count hidden app-server HTTP retries; incomplete usage is not total billed usage.',
            'Infrastructure errors have unknown task outcomes and are excluded from scored denominators.',
            'Instrument checks measure declared interactions, not independently certified scientific output.']}
    data['coverage_status']='complete' if data['complete'] else 'in_progress'
    data['publication_ready']=data['complete']
    if closure is not None:
        if closure.get('cohort')!=cohort:raise ValueError('Closure refers to another cohort')
        suspended=set(closure.get('suspended_models',[]))
        if not suspended or not suspended<=set(plan['models']):raise ValueError('Invalid suspended model list')
        missing=expected-seen
        if running:raise ValueError('Cannot close a running matrix')
        if any(model not in suspended for model,task,rep in missing):
            raise ValueError('Unattempted cells outside documented suspension')
        for model in suspended:
            failures=[r for r in attempts if r['model_requested']==model and r['status']=='infrastructure_error']
            if not failures:raise ValueError('Suspension has no observed infrastructure failure')
            if not set(r['attempt_id'] for r in failures)<=set(closure.get('infrastructure_attempts',[])):
                raise ValueError('Suspension audit omits failed attempts')
        data['coverage_status']='closed_with_documented_suspension'
        data['publication_ready']=True
        data['suspension_audit']=closure
        data['unattempted_suspended_cells']=[{'model_requested':m,'task_id':t,'repeat':n} for m,t,n in sorted(missing)]
    return data,records


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cohort',required=True)
    p.add_argument('--publish',action='store_true');p.add_argument('--closure',type=Path)
    args=p.parse_args();closure=json.loads(args.closure.read_text()) if args.closure else None
    data,records=collect(args.cohort,closure)
    private=ROOT/'research'/f'{args.cohort}-results.json';private.write_text(json.dumps(data,indent=2)+'\n')
    if args.publish:
        if not data['publication_ready']:p.error('Matrix incomplete without audited suspension; no publication')
        manifest=ROOT/'dist/records/index.json';index=json.loads(manifest.read_text())
        for name,encoded in records.items():
            (ROOT/'dist/records'/name).write_text(encoded);(ROOT/'evidence'/name).write_text(encoded)
            if './records/'+name not in index['records']:index['records'].append('./records/'+name)
        manifest.write_text(json.dumps(index,indent=2)+'\n')
        (ROOT/'dist/research'/f'{args.cohort}.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:data[k] for k in ['cohort','planned_cells','completed_cells','not_started_cells','complete']}))


if __name__=='__main__':main()
