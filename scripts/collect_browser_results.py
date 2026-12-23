"""Audit the frozen browser-chemistry cohort into a PRIVATE snapshot.

No screenshots, policy text, profiles or raw runtime messages are exported.
Publication needs a separate final visual/evidence review; this tool cannot push.
"""
import argparse
from collections import defaultdict
import hashlib
import itertools
import json
from pathlib import Path
import re
import statistics
import subprocess
from build_research import wilson

ROOT=Path(__file__).resolve().parents[1]
COHORT='browser-chemistry-cli-20261219-v1'

def median(values): return statistics.median(values) if values else None

def collect(cohort=COHORT):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',cohort):raise ValueError('Invalid cohort')
    plan=json.loads((ROOT/'docs/evaluation'/f'{cohort}.json').read_text())
    expected=set(itertools.product(plan['models'],plan['tasks'],plan['seeds']))
    rows=[];seen=set();running=[];records=[]
    for file in sorted((ROOT/'evidence/private/api-batch').glob('*/attempt.json')):
        attempt=json.loads(file.read_text())
        if attempt.get('cohort')!=cohort:continue
        cell=(attempt['model_requested'],attempt['task_id'],attempt['scene_seed'])
        if cell not in expected or cell in seen:raise ValueError('Unexpected or duplicate cell')
        seen.add(cell)
        if attempt['status'] in ('starting','running'):
            running.append(attempt['attempt_id']);continue
        if attempt.get('trial_kind')!='agent_trial':raise ValueError('Non-agent record in cohort')
        if attempt['harness_sha256']!=plan['implementation_sha256']['scripts/run_browser_trial.py']:
            raise ValueError('Runner differs from frozen protocol')
        for key in ('budget_s','max_requests','reasoning_effort','viewport','agent_method','task_revision','guidance'):
            if attempt.get(key)!=plan[key]:raise ValueError('Frozen setting mismatch: '+key)
        if 'memory_chars' in plan and attempt.get('memory_chars')!=plan['memory_chars']:
            raise ValueError('Frozen operational-note limit mismatch')
        planning_interval=plan.get('planning_interval',0)
        if attempt.get('planning_interval',0)!=planning_interval:
            raise ValueError('Frozen planning interval mismatch')
        if planning_interval:
            if (plan['agent_method']!='codex-session-screen-plan-act-v1' or attempt.get('memory_chars')!=0 or
                    attempt.get('screen_only') is not True or attempt.get('guidance')!='goal-only'):
                raise ValueError('Invalid planner method boundary')
            for field,path in [('planning_adapter_sha256','scripts/screen_planning_policy.py'),
                               ('policy_backend_sha256','scripts/eval_codex_session.py')]:
                if attempt.get(field)!=plan['implementation_sha256'].get(path):
                    raise ValueError('Frozen planner implementation mismatch')
        if attempt['repeat']!=plan['seeds'].index(attempt['scene_seed'])+1:raise ValueError('Repeat/seed mismatch')
        if attempt['status']=='infrastructure_error':
            if attempt['outcome'] is not None:raise ValueError('Infrastructure outcome must be unknown')
        elif attempt['status'] not in ('submitted','unsubmitted') or type(attempt['outcome']) is not bool:
            raise ValueError('Invalid completed attempt')
        row={k:attempt.get(k) for k in ('attempt_id','task_id','scene_seed','repeat','model_requested','agent_method',
             'status','outcome','requests','agent_wall_s','session_wall_s','stop_reason','error_kind','http_status',
             'guidance','human_interventions','screen_only','prompt_sha256','harness_sha256','memory_chars','memory_scope')}
        row.update(submitted_wall_s=None,relative_error=None,scientific_checks_passed=None,scientific_checks_required=None,
                   simulator_actions=None,simulation_s=None)
        if attempt.get('record'):
            if attempt['record']!='record.json':raise ValueError('Unexpected record path')
            record=json.loads((file.parent/'record.json').read_text())
            raw_record=json.loads((file.parent/'receiver/record.json').read_text())
            if (record['actions']!=raw_record['actions'] or record['result']!=raw_record['result'] or
                record['task']!=attempt['task_id'] or record['seed']!=attempt['scene_seed'] or
                record['result']['success']!=attempt['outcome'] or record['run_id']!=attempt['attempt_id']):
                raise ValueError('Raw receiver / enriched record / manifest mismatch')
            records.append(raw_record)
            result=record['result']; checks=result.get('checks')
            row.update(submitted_wall_s=record['metadata'].get('elapsed_wall_s'),
                       relative_error=result.get('relative_error'),
                       scientific_checks_passed=sum(c['passed'] for c in checks)+int(result.get('route',{}).get('passed',False)) if checks else int(result['success']),
                       scientific_checks_required=len(checks)+int('route' in result) if checks else 1,
                       simulator_actions=len(record['actions']),simulation_s=record['actions'][-1]['time_s'],
                       quantitative_result={k:result[k] for k in ('submitted_um','actual_um','relative_error','valid_measurements','reader_ready') if k in result},
                       dilution_wells=[{k:c[k] for k in ('well','target_um','actual_um','volume_ul','passed')} for c in checks] if checks else None)
            if 'route' in result:
                row['serial_procedure']={'route_passed':result['route']['passed'],'missing_links':result['route']['missing_links'],
                     'off_route_transfers':len(result['route']['violations']),
                     'fresh_measurement_wells':sum(c['measurement_fresh'] for c in checks),
                     'endpoint_wells':sum(c['endpoint_passed'] for c in checks)}
            if 'calibration_checks' in result:
                row['scientific_checks_passed']=sum(result['calibration_checks'].values())
                row['scientific_checks_required']=len(result['calibration_checks'])
                row['calibration_procedure']={
                    'checks':result['calibration_checks'],
                    'fit':result['calibration'],
                    'current_sample_reading_ids':result['current_sample_reading_ids'],
                    'bracketed_sample_reading_ids':result['bracketed_sample_reading_ids']}
            row['record_sha256']=hashlib.sha256((file.parent/'record.json').read_bytes()).hexdigest()
        trace=file.parent/'trace.jsonl';calls=[json.loads(x) for x in trace.read_text().splitlines()] if trace.exists() else []
        if planning_interval:
            from screen_planning_policy import PlanningState
            state=PlanningState(planning_interval);worker_calls=0
            for call in calls:
                expected_role='planner' if state.due() else 'worker'
                if call.get('policy_role')!=expected_role:raise ValueError('Planner checkpoint schedule mismatch')
                if expected_role=='planner':
                    state.reserve()
                    try:length=state.accept(call['text'])
                    except ValueError:
                        if 'planning_error' not in call:raise ValueError('Unmarked invalid plan')
                    else:
                        if call.get('operational_plan_chars')!=length or 'planning_error' in call:
                            raise ValueError('Planner update metadata mismatch')
                    if 'action' in call:raise ValueError('Planner output reached action channel')
                else:
                    worker_calls+=1
                    if 'action' in call and 'action_error' not in call:state.action_dispatched()
            pending=attempt['requests']-len(calls)
            if pending not in (0,1):raise ValueError('Invalid incomplete planner request accounting')
            expected_planner=state.requests+int(bool(pending) and state.due())
            expected_worker=worker_calls+int(bool(pending) and not state.due())
            # A request reserved just as the wall budget expires can have no
            # role reservation. This is incomplete accounting, not a free call.
            if attempt.get('stop_reason')=='wall_budget' and pending and attempt.get('planner_requests')+attempt.get('worker_requests')==len(calls):
                expected_planner=state.requests;expected_worker=worker_calls
            if (attempt.get('planner_requests')!=expected_planner or attempt.get('worker_requests')!=expected_worker or
                    attempt.get('planner_updates')!=state.updates or attempt.get('dispatched_ui_actions')!=state.ui_actions):
                raise ValueError('Planner request/action accounting mismatch')
            row.update({k:attempt[k] for k in ('planning_interval','planner_requests','planner_updates','worker_requests',
                'dispatched_ui_actions','planning_adapter_sha256','policy_backend_sha256')})
        row['completed_policy_calls']=len(calls)
        row['invalid_action_responses']=sum('action_error' in c for c in calls)
        if attempt.get('memory_chars'):
            note_lengths=[c['operational_note_chars'] for c in calls if 'operational_note_chars' in c]
            row['operational_note_updates']=len(note_lengths)
            row['median_operational_note_chars']=median(note_lengths)
        row['median_completed_call_s']=median([c['request_wall_s'] for c in calls])
        for label in ('input','output'):
            values=[c.get('usage',{}).get(label+'_tokens') for c in calls]
            observed=[v for v in values if type(v) is int and v>=0]
            row['reported_'+label+'_tokens']=sum(observed) if observed else None
            row[label+'_usage_reported_calls']=len(observed)
        row['usage_complete']=(len(calls)==attempt['requests'] and all(
            type(c.get('usage',{}).get('input_tokens')) is int and type(c.get('usage',{}).get('output_tokens')) is int for c in calls))
        rows.append(row)
    # Recompute every submitted result from the original engine in a separate
    # evaluator process. This data is never passed to the tested screenshot policy.
    code="import{readFileSync}from'node:fs';import{replay}from'./dist/modules/engine-registry.mjs';for(const r of JSON.parse(readFileSync(0,'utf8'))){const v=replay(r);if(!v.sealed||v.success!==r.result.success)throw Error('Replay mismatch');}"
    subprocess.run(['node','--input-type=module','-e',code],input=json.dumps(records),text=True,cwd=ROOT,check=True,capture_output=True)
    grouped=defaultdict(list)
    for row in rows:grouped[(row['task_id'],row['model_requested'])].append(row)
    groups=[]
    for (task,model),cells in sorted(grouped.items()):
        scored=[r for r in cells if r['status']!='infrastructure_error'];k=sum(r['outcome'] is True for r in scored);n=len(scored)
        groups.append({'task_id':task,'model_requested':model,'attempts':len(cells),'scored':n,'successes':k,
                       'infrastructure':len(cells)-n,'wilson95':wilson(k,n),'success_rate':k/n if n else None,
                       'median_submitted_wall_s':median([r['submitted_wall_s'] for r in scored if r['submitted_wall_s'] is not None]),
                       'submitted_time_n':sum(r['submitted_wall_s'] is not None for r in scored),
                       'median_policy_calls':median([r['requests'] for r in scored])})
    return {'schema':'skydivetolab.browser-comparison.v1','cohort':cohort,'planned_cells':len(expected),
            'completed_cells':len(rows),'running_attempts':running,'not_started_cells':len(expected-seen),
            'complete':len(rows)==len(expected) and not running,'publication_reviewed':False,
            'attempts':rows,'groups':groups,'limitations':plan['limits']}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--cohort',default=COHORT)
    args=parser.parse_args();data=collect(args.cohort)
    out=ROOT/'research'/f'{args.cohort}-results.json';out.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:data[k] for k in ('completed_cells','running_attempts','not_started_cells','complete','groups')},indent=2))
