"""Gate and summarize the separately frozen XRD component comparison.

Default writes a private summary only. --preview permits incomplete private
development summaries; --publish requires every cell and hash-bound review.
Never sends model requests or exposes raw policy/native traces.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import statistics

from build_research import wilson
from collect_model_results import collect
from run_xrd_resource_comparison import validate
from xrd_save_state import save_state

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def median(values):
    return statistics.median(values) if values else None


def verify_review(folder, raw):
    file=folder/'resource-review.json'
    if not file.is_file(): raise ValueError('Missing actual video/record review: '+raw['attempt_id'])
    review=json.loads(file.read_text())
    if (review.get('attempt_id')!=raw['attempt_id'] or not review.get('reviewed_by')
            or review.get('manifest_sha256')!=digest(folder/'attempt.json')):
        raise ValueError('Review is not bound to this terminal attempt')
    video=folder/'screen.mp4'
    if video.is_file():
        if review.get('original_video_ending_reviewed') is not True or review.get('video_sha256')!=digest(video):
            raise ValueError('Original video must actually be reviewed and hash-bound')
    elif raw['status']!='infrastructure_error' or review.get('video_not_created_before_infrastructure_failure') is not True:
        raise ValueError('Missing original recording')
    if raw.get('record'):
        if review.get('exported_record_reviewed') is not True or review.get('record_sha256')!=digest(folder/'record.json'):
            raise ValueError('Exported record must actually be reviewed and hash-bound')
    elif review.get('no_submission_trace_reviewed') is not True:
        raise ValueError('Unsubmitted attempt requires actual trace review')
    if raw['status']!='infrastructure_error' and review.get('ready_interface_reviewed') is not True:
        raise ValueError('Non-infrastructure result lacks confirmed task interface')
    return digest(file)


def build(plan_file, preview=False):
    master=json.loads(plan_file.read_text());plans={}
    for cohort,sha in master['cohort_plan_sha256'].items():
        file=ROOT/'docs/evaluation'/f'{cohort}.json'
        if digest(file)!=sha:raise ValueError('Frozen cohort plan changed')
        plans[cohort]=json.loads(file.read_text())
    validate(master,plans)
    collected={cohort:collect(cohort) for cohort in plans}
    complete=all(data['complete'] for data,records in collected.values())
    if not preview and not complete:raise ValueError('Comparison is incomplete; private --preview only')
    attempts=[];exports={};reviews={};positions={}
    for i,cell in enumerate(master['cells']):
        positions[(cell['cohort'],cell['task'],cell['model'],cell['repeat'])]=i+1
    for cohort,(data,records) in collected.items():
        exports.update(records)
        for raw_row in data['attempts']:
            row=dict(raw_row);folder=ROOT/'evidence/private/api-batch'/row['attempt_id']
            raw=json.loads((folder/'attempt.json').read_text())
            if raw.get('task_revision')!='original-scope-v1':raise ValueError('Different XRD task revision')
            key=(cohort,row['task_id'],row['model_requested'],row['repeat'])
            row['execution_order']=positions[key]
            record=json.loads((folder/'record.json').read_text()) if raw.get('record') else None
            row['save_configuration']=save_state(record)
            subtasks={s['subtask_id']:s['success'] for s in record['upstream']['subtasks']} if record else {}
            row['angle_interaction_latch_S4']=subtasks.get('S4')
            row['save_interaction_latch_S8']=subtasks.get('S8')
            trace=folder/'trace.jsonl';calls=[json.loads(l) for l in trace.read_text().splitlines()] if trace.exists() else []
            row['completed_document_searches']=sum(c.get('action',{}).get('action')=='library_search' for c in calls)
            row['completed_document_reads']=sum(c.get('action',{}).get('action')=='library_read' for c in calls)
            if not preview:
                reviews[row['attempt_id']]=verify_review(folder,raw)
                row['review_sha256']=reviews[row['attempt_id']]
            attempts.append(row)
    attempts.sort(key=lambda row:row['execution_order'])
    continuation_audits=[]
    for file in sorted((ROOT/'docs/evaluation').glob('xrd-resource-continuation-*.json')):
        audit=json.loads(file.read_text())
        if audit.get('master_plan_sha256')!=digest(plan_file):continue
        prefix=audit.get('preserved_prefix',[])
        if ([p['cell'] for p in prefix]+audit.get('remaining_cells',[])!=master['cells']
                or audit.get('whole_trial_retry') is not False or audit.get('timeout_or_budget_increase') is not False):
            raise ValueError('Continuation changed the original cells or settings')
        for preserved in prefix:
            row=next((r for r in attempts if r['attempt_id']==preserved['attempt_id']),None)
            folder=ROOT/'evidence/private/api-batch'/preserved['attempt_id']
            if (row is None or row['status']!=preserved['status'] or row['outcome']!=preserved['outcome']
                    or digest(folder/'attempt.json')!=preserved['manifest_sha256']
                    or digest(folder/'resource-review.json')!=preserved['review_sha256']):
                raise ValueError('Continuation does not preserve actual reviewed prefix')
        continuation_audits.append({'path':str(file.relative_to(ROOT)),'sha256':digest(file),
                                   'preserved_attempts':len(prefix),'never_started_suffix_cells':len(audit['remaining_cells']),
                                   'whole_trial_retry':False,'settings_unchanged':True})
    grouped=defaultdict(list)
    for row in attempts:grouped[(row['model_requested'],row['agent_method'])].append(row)
    groups=[]
    for (model,method),rows in sorted(grouped.items()):
        scored=[r for r in rows if r['status']!='infrastructure_error']
        successes=sum(r['outcome'] is True for r in scored)
        observed=[r['save_configuration']['consistent_save_state'] for r in rows
                  if r['save_configuration']['consistent_save_state'] is not None]
        groups.append({'model_requested':model,'agent_method':method,'attempts':len(rows),
                       'scored_attempts':len(scored),'successes':successes,
                       'infrastructure_unknown':len(rows)-len(scored),
                       'success_rate_conditional':successes/len(scored) if scored else None,
                       'wilson95_conditional':wilson(successes,len(scored)),
                       'save_configuration_observed':len(observed),'save_configuration_true':sum(observed),
                       'save_configuration_unknown':len(rows)-len(observed),
                       'median_policy_requests_all_attempts':median([r['requests'] for r in rows]),
                       'median_submitted_wall_s':median([r['submitted_wall_s'] for r in scored if r['submitted_wall_s'] is not None]),
                       'median_agent_wall_s_scored':median([r['agent_wall_s'] for r in scored if r['agent_wall_s'] is not None]),
                       'total_document_lookup_attempts':sum(r.get('library_lookups',0) for r in rows),
                       'completed_document_reads':sum(r['completed_document_reads'] for r in rows)})
    pairs=[]
    models=next(iter(plans.values()))['models'];repeats=next(iter(plans.values()))['repeats']
    for model in models:
        for repeat in repeats:
            rows=[r for r in attempts if r['model_requested']==model and r['repeat']==repeat]
            goal=next((r for r in rows if r['agent_method']=='codex-session-screen-json-v2'),None)
            library=next((r for r in rows if r['agent_method']=='codex-session-resource-library-v1'),None)
            both=bool(goal and library and goal['submitted_wall_s'] is not None and library['submitted_wall_s'] is not None)
            pairs.append({'model_requested':model,'repeat':repeat,
                          'goal_attempt_id':goal['attempt_id'] if goal else None,
                          'library_attempt_id':library['attempt_id'] if library else None,
                          'both_submitted':both,
                          'submitted_time_library_minus_goal_s':round(library['submitted_wall_s']-goal['submitted_wall_s'],6) if both else None,
                          'policy_requests_library_minus_goal':library['requests']-goal['requests'] if goal and library else None,
                          'selection':'All submitted pairs irrespective of pass/fail; unavailable members remain explicit.'})
    data={'schema':'skydivetolab.xrd-resource-comparison.v1','study':master['study'],
          'master_plan_sha256':digest(plan_file),'cohort_plan_sha256':master['cohort_plan_sha256'],
          'evaluated_implementation_commit':next(iter(plans.values()))['evaluated_implementation_commit'],
          'analysis_implementation_sha256':{str(p.relative_to(ROOT)):digest(p) for p in
              [Path(__file__).resolve(),ROOT/'scripts/collect_model_results.py',ROOT/'scripts/xrd_save_state.py']},
          'planned_cells':master['planned_cells'],'completed_cells':len(attempts),'complete':complete,
          'publication_ready':complete and not preview and len(reviews)==master['planned_cells'],
          'preview_only':preview,'attempts':attempts,'groups':groups,'pairs':pairs,
          'review_sha256_by_attempt':reviews,
          'continuation_audits':continuation_audits,
          'execution_guided_evolution':False,'full_sciencecua_reproduction':False,
          'limits':['Known deterministic XRD scene with repeated stochastic agent runs, not independent scientific instances or held-out tasks.',
                    'The fixed library was constructed by requested Sol after source-format development; query retrieval is project-defined.',
                    'Requested CLI model labels do not verify internal model identities or constitute independent API backbone comparisons.',
                    'No hard generation-token/dollar cap; incomplete request usage is not zero or complete billed usage.',
                    'Original declared checks are interaction latches, not independent scientific correctness. The save-configuration proxy has separate limited scope.',
                    'Fixed alternating order is not randomized; tiny samples, within-model order imbalance and missingness preclude a causal ranking.',
                    'Any audited infrastructure continuation preserves failed cells and introduces an explicit timing gap before never-started cells.',
                    'Development attempts, original scripted controls and construction requests are excluded from this formal matrix.']}
    return data,collected,exports


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,default=ROOT/'docs/evaluation/xrd-resource-comparison-20261219-v1.json')
    parser.add_argument('--preview',action='store_true');parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    if args.preview and args.publish:parser.error('Preview cannot publish')
    data,collected,records=build(args.plan,args.preview)
    private=ROOT/'research'/('xrd-resource-comparison-preview.json' if args.preview else 'xrd-resource-comparison.json')
    private.write_text(json.dumps(data,indent=2)+'\n')
    if args.publish:
        if not data['publication_ready']:raise ValueError('Not ready for publication')
        index_file=ROOT/'dist/records/index.json';index=json.loads(index_file.read_text())
        targets={}
        for name,encoded in records.items():
            for destination in (ROOT/'dist/records'/name,ROOT/'evidence'/name):
                targets[destination]=encoded
            if './records/'+name not in index['records']:index['records'].append('./records/'+name)
        for cohort,(summary,exports) in collected.items():
            targets[ROOT/'dist/research'/f'{cohort}.json']=json.dumps(summary,indent=2)+'\n'
        targets[ROOT/'dist/research/xrd-resource-comparison.json']=json.dumps(data,indent=2)+'\n'
        # Check every immutable destination before making any publication write.
        for destination,encoded in targets.items():
            if destination.exists() and destination.read_text()!=encoded:
                raise ValueError('Would overwrite a different public artifact: '+destination.name)
        for destination,encoded in targets.items():destination.write_text(encoded)
        index_file.write_text(json.dumps(index,indent=2)+'\n')
    print(json.dumps({k:data[k] for k in ['planned_cells','completed_cells','complete','publication_ready','preview_only']}))


if __name__=='__main__':main()
