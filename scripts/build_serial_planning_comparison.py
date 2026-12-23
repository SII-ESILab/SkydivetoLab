"""Summarize the separately frozen direct/planner serial study.

Final artifacts require exact complete reviewed public cohorts and frozen plan
bindings. --preview reads private snapshots and writes only a private preview.
No model call, evidence publication, or alteration of old cohorts occurs here.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import statistics
from build_research import wilson

ROOT=Path(__file__).resolve().parents[1]
STUDY='serial-planning-cli-20261219-v1'
COHORTS={'direct':'browser-serial-direct-cli-20261219-v3',
         'plan-act':'browser-serial-plan-act-cli-20261219-v1'}
MODELS=['gpt-5.6-sol','gpt-5.6-terra']
SEEDS=[601,602,603]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def median(values):return statistics.median(values) if values else None


def load(preview=False):
    master_file=ROOT/'docs/evaluation'/f'{STUDY}.json'
    master=json.loads(master_file.read_text());rows=[];sources=[]
    expected={(m,s) for m in MODELS for s in SEEDS}
    expected_master={(c,'serial',m,s) for c in COHORTS.values() for m,s in expected}
    identities=[(c['cohort'],c['task'],c['model'],c['seed']) for c in master['cells']]
    if set(identities)!=expected_master or len(identities)!=12 or master['planned_cells']!=12:
        raise ValueError('Incorrect frozen master coverage')
    for condition,cohort in COHORTS.items():
        plan_file=ROOT/'docs/evaluation'/f'{cohort}.json';plan=json.loads(plan_file.read_text())
        if sha(plan_file)!=master['cohort_plan_sha256'].get(cohort):raise ValueError('Frozen cohort plan changed')
        method='codex-session-screen-json-v2' if condition=='direct' else 'codex-session-screen-plan-act-v1'
        interval=0 if condition=='direct' else 8
        if (plan['models']!=MODELS or plan['seeds']!=SEEDS or plan['tasks']!=['serial'] or
                plan['agent_method']!=method or plan['planning_interval']!=interval or
                plan['budget_s']!=480 or plan['max_requests']!=100 or plan['task_revision']!='browser-serial-v2'):
            raise ValueError('Unexpected frozen study settings')
        source=ROOT/(f'research/{cohort}-results.json' if preview else f'dist/research/{cohort}.json')
        data=json.loads(source.read_text())
        if data.get('cohort')!=cohort or data.get('planned_cells')!=6:raise ValueError('Wrong cohort')
        if not preview:
            if not data.get('complete') or not data.get('publication_reviewed') or data.get('running_attempts'):
                raise ValueError('Both final cohorts must be complete and publication-reviewed')
            if (data.get('plan_sha256')!=sha(plan_file) or
                    not isinstance(data.get('review_sha256'),str) or len(data['review_sha256'])!=64 or
                    not isinstance(data.get('evaluated_implementation_commit'),str) or len(data['evaluated_implementation_commit'])!=40):
                raise ValueError('Missing final plan/review/source bindings')
        cells=[(r['model_requested'],r['scene_seed']) for r in data['attempts']]
        if len(cells)!=len(set(cells)) or not set(cells)<=expected or (not preview and set(cells)!=expected):
            raise ValueError('Incorrect or duplicate matched cells')
        for raw in data['attempts']:
            if raw['task_id']!='serial' or raw['agent_method']!=method or raw.get('planning_interval',0)!=interval or raw.get('memory_chars')!=0:
                raise ValueError('Condition metadata mismatch')
            status=raw['status'];outcome=raw['outcome'];requests=raw['requests']
            if status=='infrastructure_error':
                if outcome is not None:raise ValueError('Infrastructure outcome must remain unknown')
            elif status not in ('submitted','unsubmitted') or type(outcome) is not bool:
                raise ValueError('Invalid finalized outcome')
            if status!='submitted' and raw.get('submitted_wall_s') is not None:raise ValueError('Invented submission time')
            if type(requests) is not int or not 0<=requests<=100:raise ValueError('Invalid shared request accounting')
            planner=raw.get('planner_requests',0);worker=raw.get('worker_requests',requests if condition=='direct' else None)
            if any(type(v) is not int or v<0 for v in (planner,worker)) or requests-planner-worker not in (0,1):
                raise ValueError('Invalid role request accounting')
            rows.append({**raw,'condition':condition,'cohort':cohort,'planner_requests':planner,'worker_requests':worker,
                         'unassigned_reserved_requests':requests-planner-worker})
        sources.append({'cohort':cohort,'sha256':sha(source),'plan_sha256':sha(plan_file),
            'review_sha256':data.get('review_sha256'),'evaluated_implementation_commit':data.get('evaluated_implementation_commit')})
    groups=[]
    for model,condition in itertools.product(MODELS,COHORTS):
        cells=[r for r in rows if (r['model_requested'],r['condition'])==(model,condition)]
        scored=[r for r in cells if r['status']!='infrastructure_error'];submitted=[r for r in scored if r.get('submitted_wall_s') is not None]
        n=len(scored);k=sum(r['outcome'] is True for r in scored)
        groups.append({'model_requested':model,'condition':condition,'actual_attempts':len(cells),'scored':n,'successes':k,
            'infrastructure':len(cells)-n,'success_rate':k/n if n else None,'wilson95':wilson(k,n),
            'median_submitted_wall_s':median([r['submitted_wall_s'] for r in submitted]),'submitted_time_n':len(submitted),
            'median_policy_calls':median([r['requests'] for r in scored]),'median_planner_requests':median([r['planner_requests'] for r in scored]),
            'median_worker_requests':median([r['worker_requests'] for r in scored])})
    lookup={(r['model_requested'],r['condition'],r['scene_seed']):r for r in rows};pairs=[]
    for model,seed in itertools.product(MODELS,SEEDS):
        a,b=(lookup.get((model,c,seed)) for c in COHORTS)
        observed=bool(a and b and all(r['status']!='infrastructure_error' for r in (a,b)))
        category='unobserved_or_infrastructure'
        if observed:
            category='both_passed' if a['outcome'] and b['outcome'] else 'both_failed' if not a['outcome'] and not b['outcome'] else 'planner_only_passed' if b['outcome'] else 'direct_only_passed'
        both_submitted=observed and all(r.get('submitted_wall_s') is not None for r in (a,b))
        pairs.append({'model_requested':model,'scene_seed':seed,'category':category,
            'submitted_wall_delta_planner_minus_direct_s':round(b['submitted_wall_s']-a['submitted_wall_s'],6) if both_submitted else None,
            'policy_request_delta_planner_minus_direct':b['requests']-a['requests'] if observed else None})
    audits=[]
    for path in sorted((ROOT/'docs/evaluation').glob('serial-planning-continuation-*.json')):
        audit=json.loads(path.read_text())
        if audit.get('master_plan_sha256')!=sha(master_file) or audit.get('no_whole_trial_retries') is not True:
            raise ValueError('Invalid continuation provenance')
        audits.append({'path':'docs/evaluation/'+path.name,'sha256':sha(path),'decision':audit['decision'],
                       'continuation_script_sha256':audit['continuation_script_sha256']})
    return {'schema':'skydivetolab.serial-planning-comparison.v1','study':STUDY,
        'master_plan_sha256':sha(master_file),'planned_cells':12,'completed_cells':len(rows),
        'complete':len(rows)==12,'publication_reviewed':not preview,'budget_s':480,'max_requests':100,
        'sources':sources,'continuation_audits':audits,'groups':groups,'paired_outcomes':pairs,'attempts':rows,
        'scope':'Exploratory known-task serial-v2 comparison; shared planner/worker budget, persistent worker in both conditions. Not ScienceCUA, randomized/held-out evidence or a model ranking.'}


def build(preview=False):
    data=load(preview);lookup={(r['model_requested'],r['condition'],r['scene_seed']):r for r in data['attempts']}
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7,'pdf.fonttype':42,
        'axes.spines.top':False,'axes.spines.right':False,'text.color':'#253c50','axes.labelcolor':'#253c50'})
    fig,(a,b)=plt.subplots(1,2,figsize=(6.85,3.25),gridspec_kw={'width_ratios':[1,1.3]})
    labels=[]
    for y,(model,condition) in enumerate(itertools.product(MODELS,COHORTS)):
        labels.append(('Sol' if model==MODELS[0] else 'Terra')+' / '+('direct' if condition=='direct' else 'plan'))
        for x,seed in enumerate(SEEDS):
            row=lookup.get((model,condition,seed))
            color,text=('#f0f3f5','–') if not row else ('#e9edf2','?') if row['status']=='infrastructure_error' else ('#dceee9','Pass') if row['outcome'] else ('#f7e4d6','Fail')
            a.add_patch(FancyBboxPatch((x-.42,y-.34),.84,.68,boxstyle='round,pad=0.02,rounding_size=0.05',facecolor=color,edgecolor='white'))
            a.text(x,y,text,ha='center',va='center',fontsize=7)
    a.set(xlim=(-.55,2.55),ylim=(3.6,-.6),xticks=range(3),xticklabels=SEEDS,yticks=range(4),yticklabels=labels,xlabel='Matched noise seed')
    a.tick_params(length=0)
    for spine in a.spines.values():spine.set_visible(False)
    a.set_title('A  Every planned outcome',loc='left',fontweight='bold',fontsize=8.5,pad=12)
    a.text(0,-.17,'? infrastructure unknown; – unfinished',transform=a.transAxes,fontsize=6,color='#687b89')
    bar_labels=[]
    for y,(model,seed,condition) in enumerate(itertools.product(MODELS,SEEDS,COHORTS)):
        bar_labels.append(('S' if model==MODELS[0] else 'T')+str(seed)+(' D' if condition=='direct' else ' P'))
        row=lookup.get((model,condition,seed))
        if not row:
            b.text(1,y,'unfinished',va='center',fontsize=5.5,color='#8998a3');continue
        left=0
        for key,color in [('worker_requests','#397da8'),('planner_requests','#df9c4d'),('unassigned_reserved_requests','#a7adb4')]:
            value=row[key]
            if value:b.barh(y,value,left=left,height=.68,color=color)
            left+=value
        b.text(left+1,y,str(row['requests'])+(' ?' if row['status']=='infrastructure_error' else ''),va='center',fontsize=5.8)
    b.axvline(100,color='#9aa7b1',linestyle='--',linewidth=.8)
    b.set(xlim=(0,108),ylim=(11.7,-.7),yticks=range(12),yticklabels=bar_labels,xlabel='Reserved policy requests (limit 100)')
    b.tick_params(axis='y',length=0,labelsize=5.8);b.grid(axis='x',alpha=.13);b.set_axisbelow(True)
    b.set_title('B  Per-attempt shared call allocation',loc='left',fontweight='bold',fontsize=8.5,pad=12)
    from matplotlib.patches import Patch
    b.legend(handles=[Patch(color='#397da8',label='Worker'),Patch(color='#df9c4d',label='Planner'),Patch(color='#a7adb4',label='Unassigned')],
        loc='upper left',bbox_to_anchor=(-.01,-.20),ncol=3,frameon=False,fontsize=5.5,handlelength=.8,columnspacing=.7)
    if preview:fig.suptitle(f"PRIVATE PREVIEW — {data['completed_cells']}/12 completed; not for publication",color='#a45a37',fontsize=8,y=1.02)
    fig.tight_layout(w_pad=1.5);fig.subplots_adjust(bottom=.22)
    destination=ROOT/('.local/evaluation/serial-planning-preview' if preview else 'dist/media');destination.mkdir(parents=True,exist_ok=True)
    image=destination/'serial-planning-results.png';fig.savefig(image,dpi=220,bbox_inches='tight')
    if not preview:
        figures=ROOT/'paper/figures';figures.mkdir(parents=True,exist_ok=True);fig.savefig(figures/'serial_planning_results.pdf',bbox_inches='tight')
    plt.close(fig)
    if not preview:
        target=ROOT/'dist/research/serial-planning-comparison.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(data,indent=2)+'\n')
        generated=ROOT/'paper/generated';generated.mkdir(parents=True,exist_ok=True);slash=chr(92)
        counts={'PlanningTrials':len(data['attempts']),'PlanningScored':sum(g['scored'] for g in data['groups']),
            'PlanningInfra':sum(g['infrastructure'] for g in data['groups']),'PlanningSuccesses':sum(g['successes'] for g in data['groups']),
            'PlanningObservedPairs':sum(p['category']!='unobserved_or_infrastructure' for p in data['paired_outcomes']),
            'PlanningPolicyRequests':sum(r['requests'] for r in data['attempts']),
            'PlanningPlannerRequests':sum(r['planner_requests'] for r in data['attempts']),
            'PlanningWorkerRequests':sum(r['worker_requests'] for r in data['attempts'])}
        (generated/'planning_counts.tex').write_text('\n'.join(slash+'newcommand{'+slash+key+'}{'+str(value)+'}' for key,value in counts.items())+'\n')
        lines=[]
        for group in data['groups']:
            ci='--' if group['wilson95'] is None else '[%d, %d]' % tuple(round(100*v) for v in group['wilson95'])
            wall='--' if group['median_submitted_wall_s'] is None else f"{group['median_submitted_wall_s']:.2f} ({group['submitted_time_n']})"
            calls='--' if group['median_policy_calls'] is None else f"{group['median_policy_calls']:g}"
            planner='--' if group['median_planner_requests'] is None else f"{group['median_planner_requests']:g}"
            lines.append(f"{'Sol' if group['model_requested']==MODELS[0] else 'Terra'} & {'Direct' if group['condition']=='direct' else 'Plan + act'} & {group['successes']}/{group['scored']} & {ci} & {wall} & {calls} & {planner} & {group['infrastructure']} "+r'\\')
        table=r'''\begin{table}[h!]\centering\small
\caption{Direct/planning serial-v2 comparison, seeds 601--603. Both receive 480 s and 100 total policy requests; planning calls consume this shared budget. Wilson 95\% intervals exclude infrastructure unknowns. Wall medians use submitted runs ($n$); total/planner call medians use scored attempts, including unsubmitted failures. Requested CLI identifiers are not independently verified.}
\begin{tabular}{@{}l l c c r r r c@{}}\toprule
CLI & Method & Passed & CI (\%) & Wall s ($n$) & All calls & Plan calls & Infra\\\midrule
'''+ '\n'.join(lines)+'\n'+r'\bottomrule\end{tabular}\label{tab:planning}\end{table}'+'\n'
        (generated/'planning_table.tex').write_text(table)
        descriptions=[]
        for model in MODELS:
            observed=[p for p in data['paired_outcomes'] if p['model_requested']==model and p['submitted_wall_delta_planner_minus_direct_s'] is not None]
            values=[p['submitted_wall_delta_planner_minus_direct_s'] for p in observed]
            name='Sol' if model==MODELS[0] else 'Terra'
            descriptions.append(name+(': no paired submitted time' if not values else f": ${median(values):+.2f}$ s ($n={len(values)}$)"))
        unknown_text='one infrastructure outcome remains unknown' if counts['PlanningInfra']==1 else str(counts['PlanningInfra'])+' infrastructure outcomes remain unknown'
        request_deltas=[p['policy_request_delta_planner_minus_direct'] for p in data['paired_outcomes'] if p['policy_request_delta_planner_minus_direct'] is not None]
        time_deltas=[p['submitted_wall_delta_planner_minus_direct_s'] for p in data['paired_outcomes'] if p['submitted_wall_delta_planner_minus_direct_s'] is not None]
        pair_text=(f'Observed paired total-request differences range from ${min(request_deltas):+d}$ to ${max(request_deltas):+d}$; '
            f'planning takes longer in {sum(v>0 for v in time_deltas)} observed pairs and less time in {sum(v<0 for v in time_deltas)}. ') if request_deltas and time_deltas else ''
        first_timeout=any(r['model_requested']==MODELS[0] and r['scene_seed']==601 and r['condition']=='plan-act' and
            r['status']=='infrastructure_error' and r.get('error_kind')=='request_timeout' and r.get('completed_policy_calls')==0 and
            r.get('dispatched_ui_actions')==0 for r in data['attempts'])
        failure_text=('The Sol/601 initial planner request timed out without a completed response or UI action; a linked evaluator audit allowed only untouched cells to continue. '
            if first_timeout else '')
        description=(r'\textbf{Results and availability.} All \PlanningTrials{} cells are finalized: \PlanningSuccesses{} of \PlanningScored{} scored attempts pass; '+unknown_text+'. '
            r'The ledger retains every attempt and any audited continuation without whole-trial retries. '
            r'Median paired submitted-time differences (planning minus direct) are '+ '; '.join(descriptions)+'. '
            r'Time differences omit pairs without two observed submission times. '
            +pair_text+failure_text+
            r'The \PlanningPlannerRequests{} reserved planning requests consume the same budget as worker requests, including incomplete calls. '
            r'These deterministic known-task pairs do not establish a causal effect or a general method advantage.'+'\n')
        (generated/'planning_description.tex').write_text(description)
        (destination/'serial-planning-results.json').write_text(json.dumps({'schema':'skydivetolab.figure-provenance.v1','study':STUDY,
            'master_plan_sha256':data['master_plan_sha256'],'sources':data['sources'],'continuation_audits':data['continuation_audits'],'generator_sha256':sha(Path(__file__)),
            'image_sha256':sha(image),'scope':data['scope']},indent=2)+'\n')
    print(image)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--preview',action='store_true');build(parser.parse_args().preview)
