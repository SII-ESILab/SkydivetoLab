"""Publish browser records only after complete coverage and explicit evidence review.

The review is an evaluator artifact, not a user approval request. It must bind
each completed attempt, raw record (if present) and original video by SHA256.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from collect_browser_results import collect, ROOT, COHORT


def digest(file): return hashlib.sha256(file.read_bytes()).hexdigest()


def public_record(raw, attempt, engine_sha256, *, cohort=COHORT, task_revision='browser-experiments-v1'):
    allowed=('schema','version','task','seed','actions','result')
    result={key:copy.deepcopy(raw[key]) for key in allowed}
    if raw['task']=='serial-flex':
        result['problem']=copy.deepcopy(raw['problem'])
    result.update(run_id=attempt['attempt_id'],trial_revision=task_revision,engine_sha256=engine_sha256)
    original=raw.get('metadata',{})
    result['metadata']={'operator':attempt['agent_method']+' / '+attempt['model_requested'],
                        'model_id':attempt['model_requested'],'agent_method':attempt['agent_method'],
                        'cohort':cohort,'trial_kind':'agent_trial','official_skydive':False,
                        'client':'Official Codex CLI persistent app-server session',
                        'assistance':'Visible objective and browser controls; no procedural notes',
                        'elapsed_wall_s':original.get('elapsed_wall_s') if attempt['status']=='submitted' else None}
    if raw['task']=='calibration':
        result['metadata']['assistance']+='; built-in OLS fit with intercept and inverse prediction'
    if attempt.get('memory_chars'):
        result['metadata']['assistance']+='; model-authored operational note, at most '+str(attempt['memory_chars'])+' characters'
    if attempt.get('planning_interval'):
        result['metadata']['assistance']+='; separate screenshot planner every '+str(attempt['planning_interval'])+' dispatched UI actions, shared request/wall budget'
    result['evaluation_notes']={key:attempt.get(key) for key in
                               ('attempt_id','guidance','human_interventions','screen_only','memory_chars')}
    result['evaluation_notes'].update(task_validity='active',timing_scope='Client page start to visible submission; includes setup. Replay does not certify wall time.')
    if attempt.get('planning_interval'):
        result['evaluation_notes'].update({k:attempt[k] for k in ('planning_interval','planner_requests','planner_updates',
            'worker_requests','dispatched_ui_actions','planning_adapter_sha256','policy_backend_sha256')})
    if attempt['status']=='unsubmitted':result['attempt_status']='unsubmitted'
    calls=raw.get('telemetry',{}).get('model_calls')
    if isinstance(calls,list):
        result['telemetry']={'model_calls':[{key:call.get(key) for key in ('latency_s','input_tokens','output_tokens','model_requested','model_returned')} for call in calls],
                             'latency_scope':'Full completed policy request; hidden SDK transport retries excluded.'}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--review',required=True,type=Path)
    parser.add_argument('--cohort',default=COHORT)
    args=parser.parse_args();cohort=args.cohort;data=collect(cohort)
    if not data['complete']:raise ValueError('Cohort is incomplete or active; public export refused')
    plan_file=ROOT/'docs/evaluation'/f'{cohort}.json';plan=json.loads(plan_file.read_text())
    for name,sha in plan['implementation_sha256'].items():
        if digest(ROOT/name)!=sha:raise ValueError('Frozen implementation changed before publication: '+name)
    review=json.loads(args.review.read_text())
    if review.get('cohort')!=cohort or review.get('plan_sha256')!=digest(plan_file):raise ValueError('Review is for a different plan')
    reviewed={row['attempt_id']:row for row in review.get('attempts',[])}
    if len(reviewed)!=len(review.get('attempts',[])) or set(reviewed)!={a['attempt_id'] for a in data['attempts']}:
        raise ValueError('Review must cover every actual attempt exactly once')
    index=ROOT/'dist/records/index.json';manifest=json.loads(index.read_text());exports={}
    for attempt in data['attempts']:
        folder=ROOT/'evidence/private/api-batch'/attempt['attempt_id'];item=reviewed[attempt['attempt_id']]
        if (item.get('manifest_sha256')!=digest(folder/'attempt.json') or
            item.get('original_video_sha256')!=digest(folder/'screen.mp4') or
            item.get('final_screen_sha256')!=digest(folder/'final-reviewed.png') or
            item.get('final_screen_inspected') is not True):raise ValueError('Missing or stale attempt/video review')
        if attempt['status']=='infrastructure_error':
            if item.get('task_outcome') is not None:raise ValueError('Review invents an infrastructure outcome')
            continue
        source=folder/('record.json' if attempt['status']=='submitted' else 'receiver/progress.json')
        if item.get('record_sha256')!=digest(source):raise ValueError('Missing or stale scientific record review')
        raw=json.loads(source.read_text())
        if plan.get('engine_components'):
            components={key:plan['implementation_sha256'][key] for key in plan['engine_components']}
            fingerprint=hashlib.sha256(json.dumps(components,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        else:
            components=None;fingerprint=plan['implementation_sha256']['dist/modules/engine.mjs']
        record=public_record(raw,attempt,fingerprint,cohort=cohort,task_revision=plan['task_revision'])
        if components:
            record['engine_components_sha256']=components
            record['engine_hash_scope']='SHA256 of sorted compact JSON mapping engine component paths to SHA256'
        name='browser-'+attempt['attempt_id']+'.json';exports[name]=record
        attempt['record_url']='./records/'+name
    # Validate every sanitized record through the same dashboard's independent
    # replay path before writing any public file.
    import subprocess
    code="import{readFileSync}from'node:fs';import{summarizeRun}from'./dist/modules/metrics.mjs';for(const r of JSON.parse(readFileSync(0,'utf8')))summarizeRun(r);"
    subprocess.run(['node','--input-type=module','-e',code],input=json.dumps(list(exports.values())),text=True,cwd=ROOT,check=True,capture_output=True)
    for name,record in exports.items():
        encoded=json.dumps(record,indent=2,ensure_ascii=False)+'\n'
        (ROOT/'dist/records'/name).write_text(encoded);(ROOT/'evidence'/name).write_text(encoded)
        url='./records/'+name
        if url not in manifest['records']:manifest['records'].append(url)
    index.write_text(json.dumps(manifest,indent=2)+'\n')
    data.update(publication_reviewed=True,review_sha256=digest(args.review),protocol_url=plan.get('protocol_url','https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/evaluation/BROWSER_EXPERIMENT_PROTOCOL.md'))
    target='browser-comparison.json' if cohort==COHORT else cohort+'.json'
    (ROOT/'dist/research'/target).write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'published_records':len(exports),'actual_attempts':data['completed_cells'],'public_index':len(manifest['records'])}))


if __name__=='__main__':main()
