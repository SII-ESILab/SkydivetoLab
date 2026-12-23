"""Plot the public, review-gated XRD component comparison without private data."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
METHODS=['codex-session-screen-json-v2','codex-session-resource-library-v1']
MODELS=['gpt-5.6-sol','gpt-5.6-terra']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=ROOT/'dist/research/xrd-resource-comparison.json')
    parser.add_argument('--output',type=Path,default=ROOT/'paper/figures/xrd_resource_comparison')
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args();data=json.loads(args.data.read_text());output=args.output.resolve()
    if data.get('schema')!='skydivetolab.xrd-resource-comparison.v1':raise ValueError('Unexpected result schema')
    if args.preview:
        if 'preview' not in output.name or not any(parent in output.parents for parent in [Path('/tmp'),ROOT/'.local',ROOT/'research']):
            raise ValueError('Incomplete preview must have a preview filename in a private location')
    elif (data.get('complete') is not True or data.get('publication_ready') is not True
          or data.get('preview_only') is not False or data.get('completed_cells')!=12
          or len(data.get('review_sha256_by_attempt',{}))!=12):
        raise ValueError('Final figure requires all twelve completed, actually reviewed cells')
    order=[(model,method) for model in MODELS for method in METHODS]
    groups={(g['model_requested'],g['agent_method']):g for g in data['groups']}
    rows_by={key:[r for r in data['attempts'] if (r['model_requested'],r['agent_method'])==key] for key in order}
    colors=['#274e70','#078276','#274e70','#078276'];ink='#18374b';grey='#7c8b95';orange='#b45a35'
    labels=['Sol\nGoal','Sol\nQuery','Terra\nGoal','Terra\nQuery']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':8,'axes.titlesize':9,
                         'axes.edgecolor':'#a5b3bd','axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,
                         'pdf.fonttype':42,'svg.fonttype':'none'})
    fig,axes=plt.subplots(2,2,figsize=(7.35,4.9));fig.subplots_adjust(left=.095,right=.975,bottom=.19,top=.86,hspace=.62,wspace=.46)
    for ax in axes.flat:
        ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',color='#e4ebef',lw=.5);ax.set_axisbelow(True)
    a,b,c,d=axes.flat
    a.set_title('a  Complete-check rate',loc='left',weight='bold')
    for i,key in enumerate(order):
        group=groups.get(key)
        if not group or not group['scored_attempts']:
            a.text(i,.48,'No scored\nattempt',ha='center',va='center',fontsize=7,color=grey);continue
        value=group['success_rate_conditional'];lo,hi=group['wilson95_conditional']
        if lo>value+1e-12 or hi<value-1e-12:raise ValueError('Interval inconsistent with observed fraction')
        # The unchanged Wilson routine can return +5e-17 at k=0. Clamp only
        # plotting distances against roundoff; do not rewrite stored intervals.
        a.errorbar(i,value,yerr=[[max(0,value-lo)],[max(0,hi-value)]],fmt='o',ms=5,color=colors[i],capsize=4,lw=1.2)
        a.text(i,1.085,f"{group['successes']}/{group['scored_attempts']} · U{group['infrastructure_unknown']}",ha='center',fontsize=7,color=ink)
    a.set(xlim=(-.5,3.5),ylim=(-.07,1.16),xticks=range(4),xticklabels=labels,yticks=[0,.5,1],yticklabels=['0%','50%','100%'])
    a.set_ylabel('Conditional success · Wilson 95%')
    b.set_title('b  Checks and save-time proxy',loc='left',weight='bold')
    for i,key in enumerate(order):
        rows=rows_by[key]
        for row in rows:
            x=i+(row['repeat']-2)*.12
            if row['check_fraction'] is not None:b.scatter(x,row['check_fraction'],s=20,color=colors[i],zorder=3)
            proxy=row['save_configuration']['consistent_save_state']
            if proxy is not None:b.scatter(x+.028,int(proxy),s=20,marker='s',facecolors='none',edgecolors=ink,zorder=3)
        missing=sum(r['check_fraction'] is None for r in rows)
        if missing:b.text(i,.12,f'{missing} absent\nrecord',ha='center',fontsize=6.2,color=orange)
    b.scatter([],[],s=20,color=grey,label='Declared-check fraction')
    b.scatter([],[],s=20,marker='s',facecolors='none',edgecolors=ink,label='Save-time proxy')
    b.legend(loc='center left',fontsize=6.6,frameon=False)
    b.set(xlim=(-.5,3.5),ylim=(-.07,1.12),xticks=range(4),xticklabels=labels,yticks=[0,.5,1],yticklabels=['0','0.5','1'])
    b.set_ylabel('Check fraction / proxy')
    c.set_title('c  Paired submitted time',loc='left',weight='bold')
    attempts={r['attempt_id']:r for r in data['attempts']};times=[];pair_n=0
    for j,model in enumerate(MODELS):
        pairs=[p for p in data['pairs'] if p['model_requested']==model and p['both_submitted']]
        for pair in pairs:
            goal=attempts[pair['goal_attempt_id']]['submitted_wall_s'];query=attempts[pair['library_attempt_id']]['submitted_wall_s']
            c.scatter(goal,query,s=26,marker=['o','D'][j],color=[colors[0],colors[1]][j],zorder=3)
            c.annotate(str(pair['repeat']),(goal,query),xytext=(4,3),textcoords='offset points',fontsize=6.5,color=ink)
            times.extend([goal,query]);pair_n+=1
        c.scatter([],[],s=26,marker=['o','D'][j],color=[colors[0],colors[1]][j],label=f"{['Sol','Terra'][j]} · n={len(pairs)}")
    limit=max(times+[150])*1.13;c.plot([0,limit],[0,limit],ls='--',color=grey,lw=.8)
    c.set(xlim=(0,limit),ylim=(0,limit),xlabel='Goal-only submitted time (s)',ylabel='Query submitted time (s)')
    c.legend(loc='upper left',frameon=False,fontsize=6.8)
    c.text(.97,.04,'Numbers = repetition',transform=c.transAxes,ha='right',fontsize=6.4,color=grey)
    d.set_title('d  Total policy requests',loc='left',weight='bold')
    for i,key in enumerate(order):
        rows=rows_by[key]
        for row in rows:
            x=i+(row['repeat']-2)*.12;infra=row['status']=='infrastructure_error';reads=row['completed_document_reads']
            d.scatter(x,row['requests'],s=25,marker='^' if infra else 'o',
                      facecolors=orange if infra else 'none' if i%2 and not reads else colors[i],
                      edgecolors=orange if infra else colors[i],zorder=3)
            if i%2:d.annotate(f'r{reads}',(x,row['requests']),xytext=(4,7),textcoords='offset points',fontsize=5.8,color=ink)
        if rows:
            med=statistics.median(r['requests'] for r in rows);d.plot([i-.26,i+.26],[med,med],color=colors[i],lw=1.2)
    d.set(xlim=(-.5,3.5),ylim=(0,max([r['requests'] for r in data['attempts']]+[30])*1.23),xticks=range(4),xticklabels=labels)
    d.set_ylabel('Policy requests · all attempts')
    d.scatter([],[],s=25,marker='^',color=orange,label='Infrastructure unknown')
    d.legend(loc='upper right',frameon=False,fontsize=6.2)
    if args.preview:
        fig.suptitle(f"INCOMPLETE PRIVATE PREVIEW · {data['completed_cells']}/12 finalized · not publication-ready",fontsize=9.2,color=orange,y=.97)
    else:fig.suptitle('Known-task XRD: goal-only versus query-enabled Resource-to-Skill component',fontsize=10,color=ink)
    fig.text(.075,.075,'Query availability does not imply document use. Save-time proxy ≠ independent scientific validity.',fontsize=7,color=grey)
    fig.text(.075,.043,'r = completed document reads; hollow query marker = no read. Lookups share the total request budget.',fontsize=6.5,color=grey)
    fig.text(.075,.012,f'{pair_n}/6 submitted pairs; all pass/fail outcomes retained. Fixed order, tiny known-task sample, requested CLI labels.',fontsize=6.5,color=grey)
    output.parent.mkdir(parents=True,exist_ok=True)
    for suffix in ('.png','.pdf','.svg'):fig.savefig(output.with_suffix(suffix),dpi=300,facecolor='white',bbox_inches='tight',pad_inches=.06)
    plt.close(fig)
    provenance={'schema':'skydivetolab.xrd-resource-figure.v1','input_sha256':hashlib.sha256(args.data.read_bytes()).hexdigest(),
                'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'master_plan_sha256':data['master_plan_sha256'],
                'private_preview':args.preview,'scope':('Private incomplete numerical preview; not published.' if args.preview else
                    'Public-data-only plot. No private pixels, raw policy text or inferred billed usage.')}
    output.with_suffix('.json').write_text(json.dumps(provenance,indent=2)+'\n')
    if not args.preview:
        generated=ROOT/'paper/generated';generated.mkdir(parents=True,exist_ok=True)
        table=['% Generated from the review-gated, separately frozen XRD component comparison.',
               r'\begin{tabular}{@{}lrrrrrr@{}}',r'\toprule',
               r'Model / method & Complete & Config. & U & Calls & Time (s) & Reads \\',r'\midrule']
        for key in order:
            group=groups[key];model,method=key;rows=rows_by[key]
            label=('Sol' if model.endswith('sol') else 'Terra')+(' / goal' if method==METHODS[0] else ' / query')
            calls=f"{group['median_policy_requests_all_attempts']:g}"
            time='--' if group['median_submitted_wall_s'] is None else f"{group['median_submitted_wall_s']:.1f}"
            reads='--' if method==METHODS[0] else str(group['completed_document_reads'])
            table.append(f"{label} & {group['successes']}/{group['scored_attempts']} & {group['save_configuration_true']}/{group['save_configuration_observed']} & {group['infrastructure_unknown']} & {calls} & {time} & {reads} "+r'\\')
        table += [r'\bottomrule',r'\end{tabular}']
        (generated/'xrd_resource_table.tex').write_text('\n'.join(table)+'\n')
        (generated/'xrd_resource_counts.tex').write_text('\n'.join([
            f"\\newcommand{{\\XRDResourceAttempts}}{{{data['completed_cells']}}}",
            f"\\newcommand{{\\XRDResourceScored}}{{{sum(g['scored_attempts'] for g in data['groups'])}}}",
            f"\\newcommand{{\\XRDResourceSuccesses}}{{{sum(g['successes'] for g in data['groups'])}}}",
            f"\\newcommand{{\\XRDResourceUnknown}}{{{sum(g['infrastructure_unknown'] for g in data['groups'])}}}",
            f"\\newcommand{{\\XRDResourcePairs}}{{{pair_n}}}"])+ '\n')
    print(json.dumps({'figure':str(output.with_suffix('.png')),'private_preview':args.preview}))


if __name__=='__main__':main()
