"""Build a matched-method calibration figure from audited records.

Final outputs require both complete, publication-reviewed cohorts. --preview
uses private incomplete snapshots and writes only to .local with a watermark.
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
from build_research import wilson

ROOT=Path(__file__).resolve().parents[1]
STUDY='calibration-memory-cli-20261219-v2'
COHORTS={c:f'browser-calibration-{c}-cli-20261219-v2' for c in ['direct','memory']}
MODELS=['gpt-5.6-sol','gpt-5.6-terra']
SEEDS=[501,502,503]


def median(v):return statistics.median(v) if v else None
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def load(preview=False):
    master=ROOT/'docs/evaluation'/f'{STUDY}.json'
    rows=[];sources=[]
    for condition,cohort in COHORTS.items():
        source=ROOT/(f'research/{cohort}-results.json' if preview else f'dist/research/{cohort}.json')
        data=json.loads(source.read_text())
        if data.get('cohort')!=cohort or data.get('planned_cells')!=6:raise ValueError('Wrong comparison cohort')
        if not preview and (not data.get('complete') or not data.get('publication_reviewed') or data.get('running_attempts')):
            raise ValueError('Both final cohorts must be complete and publication-reviewed')
        expected={(m,s) for m in MODELS for s in SEEDS}
        identities={(r['model_requested'],r['scene_seed']) for r in data['attempts']}
        if len(identities)!=len(data['attempts']) or not identities<=expected or (not preview and identities!=expected):
            raise ValueError('Incorrect or duplicate matched cells')
        method='codex-session-screen-json-v2' if condition=='direct' else 'codex-session-screen-memory-json-v1'
        for item in data['attempts']:
            if item['task_id']!='calibration' or item['agent_method']!=method or item.get('memory_chars')!=(0 if condition=='direct' else 1200):
                raise ValueError('Condition or memory setting mismatch')
            rows.append({**item,'condition':condition,'cohort':cohort})
        sources.append({'cohort':cohort,'sha256':digest(source),'review_sha256':data.get('review_sha256'),
                        'evaluated_implementation_commit':data.get('evaluated_implementation_commit')})
    groups=[]
    for model in MODELS:
        for condition in COHORTS:
            attempts=[r for r in rows if r['model_requested']==model and r['condition']==condition]
            scored=[r for r in attempts if r['status']!='infrastructure_error']
            submitted=[r for r in scored if r.get('submitted_wall_s') is not None]
            n=len(scored);k=sum(r['outcome'] is True for r in scored)
            checks=[r['calibration_procedure']['checks'] for r in attempts if r.get('calibration_procedure')]
            groups.append({'model_requested':model,'condition':condition,'actual_attempts':len(attempts),'scored':n,
                'successes':k,'success_rate':k/n if n else None,'wilson95':wilson(k,n),
                'infrastructure':len(attempts)-n,'median_submitted_wall_s':median([r['submitted_wall_s'] for r in submitted]),
                'submitted_time_n':len(submitted),'median_policy_calls':median([r['requests'] for r in scored]),
                'observed_calibration_checks':{name:{'passed':sum(v[name] for v in checks),'observed':len(checks)}
                     for name in checks[0]} if checks else None})
    lookup={(r['model_requested'],r['condition'],r['scene_seed']):r for r in rows}
    paired=[]
    for model in MODELS:
        categories={'both_passed':0,'both_failed':0,'note_only_passed':0,'direct_only_passed':0,'not_observed_or_infrastructure':0}
        for seed in SEEDS:
            a,b=(lookup.get((model,c,seed)) for c in COHORTS)
            if not a or not b or 'infrastructure_error' in [a['status'],b['status']]:key='not_observed_or_infrastructure'
            elif a['outcome'] and b['outcome']:key='both_passed'
            elif not a['outcome'] and not b['outcome']:key='both_failed'
            elif b['outcome']:key='note_only_passed'
            else:key='direct_only_passed'
            categories[key]+=1
        paired.append({'model_requested':model,**categories})
    return {'schema':'skydivetolab.calibration-method-comparison.v1','study':STUDY,
        'master_plan_sha256':digest(master),'planned_cells':12,'completed_cells':len(rows),
        'complete':len(rows)==12,'publication_reviewed':not preview,'sources':sources,'groups':groups,
        'paired_outcomes':paired,'attempts':rows,
        'scope':'Known-task exploratory matched seeds; both methods retain conversation and built-in OLS assistance. Not ScienceCUA or a model ranking.'}


def build(preview=False):
    data=load(preview);rows=data['attempts'];lookup={(r['model_requested'],r['condition'],r['scene_seed']):r for r in rows}
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42,
        'axes.spines.top':False,'axes.spines.right':False,'text.color':'#253c50','axes.labelcolor':'#253c50','axes.edgecolor':'#b5c2cc'})
    fig,(a,b)=plt.subplots(1,2,figsize=(6.85,2.85),gridspec_kw={'width_ratios':[1,1.16]})
    labels=[];colors=['#2477b6','#d67e35'];offsets=[-.21,-.07,.07,.21]
    for y,(model,condition) in enumerate((m,c) for m in MODELS for c in COHORTS):
        labels.append(('Sol' if model==MODELS[0] else 'Terra')+' / '+('direct' if condition=='direct' else 'note'))
        for x,seed in enumerate(SEEDS):
            row=lookup.get((model,condition,seed))
            if not row:color,text='#f0f3f5','–'
            elif row['status']=='infrastructure_error':color,text='#e9edf2','?'
            elif row['outcome']:color,text='#dceee9','Pass'
            else:color,text='#f7e4d6','Fail'
            a.add_patch(FancyBboxPatch((x-.42,y-.34),.84,.68,boxstyle='round,pad=0.02,rounding_size=0.05',facecolor=color,edgecolor='white',lw=.5))
            a.text(x,y,text,ha='center',va='center',fontsize=7,color='#264c43' if text=='Pass' else '#6c5948')
    a.set(xlim=(-.55,2.55),ylim=(3.6,-.6),xticks=range(3),xticklabels=SEEDS,yticks=range(4),yticklabels=labels)
    a.tick_params(length=0,labelsize=7);a.set_xlabel('Matched initialization seed')
    for spine in a.spines.values():spine.set_visible(False)
    a.set_title('A  All agent outcomes',loc='left',fontweight='bold',fontsize=8.5,pad=12)
    a.text(0,-.28,'? infrastructure unknown; – unfinished',transform=a.transAxes,fontsize=6,color='#687b89')
    b.axhspan(-3,3,color='#e8f1e8',alpha=.8,zorder=0);b.axhline(0,color='#aab8c4',lw=.8)
    values=[];observed=0
    for i,(model,condition) in enumerate((m,c) for m in MODELS for c in COHORTS):
        points=[]
        for j,seed in enumerate(SEEDS):
            row=lookup.get((model,condition,seed));q=row.get('quantitative_result') if row else None
            if q and q.get('actual_um',0)>0:
                value=100*(q['submitted_um']-q['actual_um'])/q['actual_um'];points.append((j+offsets[i],value));values.append(value);observed+=1
        if points:b.scatter(*zip(*points),s=31,marker='o' if condition=='direct' else 'D',color=colors[MODELS.index(model)],edgecolor='white',linewidth=.6,
            label=('Sol' if model==MODELS[0] else 'Terra')+' / '+('direct' if condition=='direct' else 'note'),zorder=3)
    if values and max(abs(v) for v in values)>10:b.set_yscale('symlog',linthresh=3);b.set_ylabel('Signed concentration error (%) · symlog')
    else:b.set_ylim(min(-3.7,min(values,default=0)-.6),max(3.7,max(values,default=0)+.6));b.set_ylabel('Signed concentration error (%)')
    b.set(xticks=range(3),xticklabels=SEEDS,xlim=(-.5,2.5),xlabel='Matched initialization seed')
    b.set_title('B  Submitted original concentration',loc='left',fontweight='bold',fontsize=8.5,pad=12)
    b.grid(alpha=.13);b.set_axisbelow(True)
    b.text(.02,.97,'Shading: ±3% target; submitted values only',transform=b.transAxes,va='top',fontsize=5.8,color='#687b89')
    if observed:b.legend(loc='lower left',fontsize=5.7,frameon=False,ncol=2)
    b.text(0,-.28,f'{observed} submitted estimates; missing values have no point',transform=b.transAxes,fontsize=6,color='#687b89')
    if preview:fig.suptitle(f"PRIVATE PREVIEW — {len(rows)}/12 completed; not for publication",fontsize=8,color='#a45a37',fontweight='bold',y=1.02)
    fig.tight_layout(pad=.7,w_pad=2.0);fig.subplots_adjust(bottom=.26)
    destination=ROOT/('.local/evaluation/calibration-figure-preview' if preview else 'dist/media');destination.mkdir(parents=True,exist_ok=True)
    image=destination/'calibration-method-results.png';fig.savefig(image,dpi=220,bbox_inches='tight')
    if not preview:
        figures=ROOT/'paper/figures';figures.mkdir(parents=True,exist_ok=True);fig.savefig(figures/'calibration_results.pdf',bbox_inches='tight')
    plt.close(fig)
    if not preview:
        (ROOT/'dist/research/calibration-memory-comparison.json').write_text(json.dumps(data,indent=2)+'\n')
        generated=ROOT/'paper/generated';generated.mkdir(parents=True,exist_ok=True);slash=chr(92)
        scored=sum(g['scored'] for g in data['groups']);infra=12-scored
        counts={'CalibrationTrials':12,'CalibrationScored':scored,'CalibrationInfra':infra,'CalibrationNumeric':observed,
            'CalibrationSuccesses':sum(g['successes'] for g in data['groups']),
            'CalibrationMaxErrorPercent':f"{max((abs(v) for v in values),default=0):.3f}" if values else '--'}
        (generated/'calibration_counts.tex').write_text('\n'.join(slash+'newcommand{'+slash+k+'}{'+str(v)+'}' for k,v in counts.items())+'\n')
        lines=[]
        for g in data['groups']:
            ci='--' if not g['wilson95'] else '[%d, %d]' % tuple(round(100*x) for x in g['wilson95'])
            wall='--' if g['median_submitted_wall_s'] is None else f"{g['median_submitted_wall_s']:.2f} ({g['submitted_time_n']})"
            calls='--' if g['median_policy_calls'] is None else f"{g['median_policy_calls']:g}"
            lines.append(f"{'Sol' if g['model_requested']==MODELS[0] else 'Terra'} & {'Direct' if g['condition']=='direct' else 'Note'} & {g['successes']}/{g['scored']} & {ci} & {wall} & {calls} & {g['infrastructure']} "+r'\\')
        table=r'\begin{table}[h!]\centering\small'+'\n'+r'\caption{Calibration direct/note comparison, seeds 501--503, 480 s/100 calls. Both retain conversation and built-in OLS. Wilson intervals exclude unknown infrastructure outcomes; wall medians use submitted attempts ($n$).}'+'\n'+r'\begin{tabular}{@{}l l c c r r c@{}}\toprule'+'\n'+r'CLI & Method & Complete & CI (\%) & Wall s ($n$) & Calls & Infra\\\midrule'+'\n'+'\n'.join(lines)+'\n'+r'\bottomrule\end{tabular}\label{tab:calibration}\end{table}'+'\n'
        (generated/'calibration_table.tex').write_text(table)
        provenance={'schema':'skydivetolab.figure-provenance.v1','study':STUDY,'sources':data['sources'],
            'master_plan_sha256':data['master_plan_sha256'],'generator_sha256':digest(Path(__file__)),
            'image_sha256':digest(image),'scope':data['scope']}
        (destination/'calibration-method-results.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print(image)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--preview',action='store_true');build(p.parse_args().preview)
