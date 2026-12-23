"""Combine reviewed cohorts and generate the model table and scientific figure.

Use --preview only for internal layout work on incomplete data. Publication
requires completed or explicitly closed cohort snapshots, with no running cells.
"""
import argparse
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[1]
MAIN='codex-session-comparison-20261219-v2'
SOL='codex-session-sol-supplement-20261219-v1'
TASKS=['eds-point','eds-area-maps','sem-scan','xrd-scan']
NAMES={'eds-point':'EDS point analysis','eds-area-maps':'EDS area composite',
       'sem-scan':'SEM acquisition','xrd-scan':'XRD acquisition'}
SYSTEMS=[('skydive','Skydive service','#138e91'),
         ('gpt-5.6-terra','CLI / terra (requested)','#526fc5'),
         ('gpt-5.6-sol','CLI / sol (requested)','#cd8940')]


def med(values):return statistics.median(values) if values else None


def build(preview=False):
    root=ROOT/'research' if preview else ROOT/'dist/research'
    suffix='-results.json' if preview else '.json'
    inputs=[json.loads((root/(name+suffix)).read_text()) for name in [MAIN,SOL]]
    if not preview and any(not d.get('publication_ready') for d in inputs):
        raise ValueError('Cohort is not ready for publication')
    skydive=json.loads((ROOT/'dist/research/results.json').read_text())
    rows=[]
    for task in TASKS:
        group=next(g for g in skydive['groups'] if g['task_id']==task and g.get('cohort')=='comparison-20261219-screen-v1')
        rows.append({'task_id':task,'system':'skydive','cohort':group['cohort'],
            'scored_attempts':group['attempts'],'successes':group['successes'],
            'success_rate':group['success_rate'],'wilson95':group['wilson95'],
            'infrastructure_errors':0,'median_submitted_wall_s':group['median_wall_s'],
            'submitted_time_n':group['attempts'],'median_policy_calls':None})
        for model in ['gpt-5.6-terra','gpt-5.6-sol']:
            data=inputs[model=='gpt-5.6-sol']
            source=next((g for g in data['groups'] if g['task_id']==task and g['model_requested']==model),None)
            calls=[r['requests'] for r in data['attempts'] if r['task_id']==task and r['model_requested']==model and r['status']!='infrastructure_error']
            row={'task_id':task,'system':model,'cohort':data['cohort'],
                 'scored_attempts':0,'successes':0,'success_rate':None,'wilson95':None,
                 'infrastructure_errors':0,'median_submitted_wall_s':None,'submitted_time_n':0}
            if source:row.update({k:source[k] for k in row if k in source})
            row['median_policy_calls']=med(calls);rows.append(row)
    data={'schema':'skydivetolab.system-comparison.v1','preview':preview,
          'tasks':TASKS,'rows':rows,'cli_attempts':sum(len(d['attempts']) for d in inputs),
          'cli_infrastructure_errors':sum(r['status']=='infrastructure_error' for d in inputs for r in d['attempts']),
          'cli_not_run':sum(d['not_started_cells'] for d in inputs),
          'cohort_coverage':[{k:d.get(k) for k in ['cohort','planned_cells','completed_cells','not_started_cells','coverage_status']} for d in inputs],
          'missingness_caveat':'Infrastructure failures may depend on service and task behavior; scored rates are conditional on obtaining an evaluable outcome. Wilson intervals do not correct this selection.',
          'interpretation':'Agent-system comparison with matched task/interface/180s budget, not a pure backbone speed or quality ranking. Requested CLI identities are not independently verified. CLI per-request timeout40s; output-token cap unavailable. Infrastructure outcomes unknown. Report submitted wall times only with their sample counts.'}
    generated=ROOT/'paper/generated';generated.mkdir(exist_ok=True,parents=True)
    lines=[]
    for task in TASKS:
        for i,(model,label,color) in enumerate(SYSTEMS):
            row=next(r for r in rows if r['task_id']==task and r['system']==model)
            n=row['scored_attempts'];score=f"{row['successes']}/{n}" if n else '--'
            ci='--' if not row['wilson95'] else '[%d, %d]' % tuple(round(100*v) for v in row['wilson95'])
            wall='--' if row['median_submitted_wall_s'] is None else f"{row['median_submitted_wall_s']:.2f}"
            lines.append(f"{NAMES[task] if i==0 else ''} & {label} & {score} & {ci} & {wall} & {row['infrastructure_errors']} "+r'\\')
        lines.append(r'\addlinespace[3pt]')
    table=r'\begin{table}[h!]\centering\small'+'\n'+r'\caption{Matched instrument tasks and a 180-s trial budget. Passed/scored excludes infrastructure errors (Infra); 95\% intervals are Wilson. Wall medians use submitted runs, including failed submissions. CLI names are requested identifiers.}'+'\n'+r'\begin{tabularx}{\linewidth}{@{}l X c c r r@{}}\toprule'+'\n'+r'Task & Agent system & Passed & CI (\%) & Wall (s) & Infra\\\midrule'+'\n'+'\n'.join(lines)+'\n'+r'\bottomrule\end{tabularx}\label{tab:systems}\end{table}'+'\n'
    (generated/'model_table.tex').write_text(table)
    macros={'CLITrials':data['cli_attempts'],'CLIInfra':data['cli_infrastructure_errors'],
            'CLIScored':data['cli_attempts']-data['cli_infrastructure_errors'],'CLINotRun':data['cli_not_run']}
    slash=chr(92)
    (generated/'model_counts.tex').write_text('\n'.join(slash+'newcommand{'+slash+k+'}{'+str(v)+'}' for k,v in macros.items())+'\n')
    plot(data)
    path=ROOT/('research/model-comparison-preview.json' if preview else 'dist/research/model-comparison.json')
    path.write_text(json.dumps(data,indent=2)+'\n');return data


def plot(data):
    (ROOT/'paper/figures').mkdir(parents=True,exist_ok=True)
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'pdf.fonttype':42,
        'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#172e45','text.color':'#172e45'})
    fig,(a,b)=plt.subplots(1,2,figsize=(10.4,3.85),gridspec_kw={'width_ratios':[1.25,1]})
    for j,(model,label,color) in enumerate(SYSTEMS):
        for i,task in enumerate(TASKS):
            row=next(r for r in data['rows'] if r['system']==model and r['task_id']==task);y=i+(j-1)*.22
            if row['wilson95'] is not None:
                lo,hi=row['wilson95'];a.plot([lo*100,hi*100],[y,y],color=color,linewidth=1.6,alpha=.7)
                a.scatter(row['success_rate']*100,y,c=color,s=32,zorder=3)
                a.text(105,y,f"{row['successes']}/{row['scored_attempts']}",va='center',fontsize=8,color=color)
            if row['median_submitted_wall_s'] is not None:
                b.scatter(row['median_submitted_wall_s'],y,c=color,s=38,zorder=3)
                b.text(row['median_submitted_wall_s']+4,y,f"n={row['submitted_time_n']}",va='center',fontsize=7.5,color=color)
        a.scatter([],[],c=color,s=32,label=label)
    a.set(yticks=range(4),yticklabels=[NAMES[t] for t in TASKS],xlim=(-4,122),xticks=[0,50,100],xlabel='Declared-check completion (%)')
    b.set(yticks=range(4),yticklabels=[],xlim=(0,185),xlabel='Median Start to Submit (s)')
    for ax in [a,b]:ax.invert_yaxis();ax.set_ylim(3.55,-.55);ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
    a.set_title('A  Completion and 95% intervals',loc='left',fontsize=11,weight='bold')
    b.set_title('B  Submitted task wall time',loc='left',fontsize=11,weight='bold')
    fig.legend(*a.get_legend_handles_labels(),loc='upper center',ncol=3,frameon=False,bbox_to_anchor=(.57,1.04),fontsize=9)
    note=f"CLI cohorts: {data['cli_attempts']} attempts; {data['cli_infrastructure_errors']} infrastructure errors; {data['cli_not_run']} not run. Not a backbone speed ranking."
    if data['preview']:note='INTERNAL PREVIEW - incomplete data. '+note
    fig.text(.12,.015,note,fontsize=8,color='#5a6875')
    fig.tight_layout(rect=[0,.07,1,.96]);fig.savefig(ROOT/'paper/figures/model_results.pdf',bbox_inches='tight')
    if not data['preview']:fig.savefig(ROOT/'dist/media/model-comparison.png',dpi=180,bbox_inches='tight')
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--preview',action='store_true');args=p.parse_args()
    d=build(args.preview);print(json.dumps({k:d[k] for k in ['preview','cli_attempts','cli_infrastructure_errors','cli_not_run']}))
