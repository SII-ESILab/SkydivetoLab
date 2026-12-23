"""Plot reviewed serial-task records, or a private incomplete preview.

Unfinished cells and infrastructure outcomes remain missing. Development
controls never enter this figure or its denominators.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
COHORT='browser-serial-cli-20261219-v2'
MODELS=['gpt-5.6-sol','gpt-5.6-terra']
COLORS=['#2477b6','#d67e35']


def build(preview=False):
    source=ROOT/('research/'+COHORT+'-results.json' if preview else 'dist/research/'+COHORT+'.json')
    data=json.loads(source.read_text())
    plan=json.loads((ROOT/'docs/evaluation'/f'{COHORT}.json').read_text())
    if data.get('cohort')!=COHORT:raise ValueError('Wrong serial cohort')
    if not preview and (not data.get('complete') or not data.get('publication_reviewed') or data.get('running_attempts')):
        raise ValueError('Final figures require complete, reviewed serial results')
    cells={(r['model_requested'],r['scene_seed']):r for r in data['attempts']}
    if len(cells)!=len(data['attempts']):raise ValueError('Duplicate serial cell')
    expected={(m,s) for m in MODELS for s in plan['seeds']}
    if not set(cells)<=expected or (not preview and set(cells)!=expected):raise ValueError('Incorrect serial matrix coverage')
    destination=ROOT/('.local/evaluation/serial-figure-preview' if preview else 'paper/figures')
    destination.mkdir(parents=True,exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42,
        'axes.spines.top':False,'axes.spines.right':False,'text.color':'#253c50',
        'axes.labelcolor':'#253c50','axes.edgecolor':'#b5c2cc'})
    fig,(a,b)=plt.subplots(1,2,figsize=(6.85,2.75),gridspec_kw={'width_ratios':[1.27,1]})
    order=[(model,seed) for seed in plan['seeds'] for model in MODELS]
    labels=[]
    for y,(model,seed) in enumerate(order):
        labels.append(('Sol' if model==MODELS[0] else 'Terra')+' / '+str(seed))
        row=cells.get((model,seed));p=row.get('serial_procedure') if row else None
        unknown=not row or row['status']=='infrastructure_error'
        values=[p.get('endpoint_wells') if p else None,p.get('fresh_measurement_wells') if p else None,
                int(p['route_passed']) if p else None,int(row['outcome']) if row and not unknown else None]
        for x,(value,total) in enumerate(zip(values,[3,3,1,1])):
            if value is None:color='#f0f3f5';text='?' if row and unknown else '-'
            else:color='#dceee9' if value==total else '#f7e4d6';text=f'{value}/{total}' if total==3 else 'Pass' if value else 'Fail'
            a.add_patch(FancyBboxPatch((x-.43,y-.34),.86,.68,boxstyle='round,pad=0.02,rounding_size=0.05',
                                      facecolor=color,edgecolor='white',lw=.5))
            a.text(x,y,text,ha='center',va='center',fontsize=7,color='#264c43' if color=='#dceee9' else '#6c5948')
    a.set(xlim=(-.55,3.5),ylim=(len(order)-.5,-.6),xticks=range(4),xticklabels=['Targets','Fresh reads','Route','Finish'],
          yticks=range(len(order)),yticklabels=labels)
    a.tick_params(length=0,labelsize=7);a.xaxis.tick_top()
    for spine in a.spines.values():spine.set_visible(False)
    a.set_title('A  Endpoints and procedural checks',loc='left',fontweight='bold',fontsize=8.5,y=1.17,pad=0)
    a.text(0,-.08,'Targets/reads: wells. Route/finish: runs.',transform=a.transAxes,fontsize=6,color='#687b89')
    submitted=[]
    for j,model in enumerate(MODELS):
        rows=[r for r in data['attempts'] if r['model_requested']==model and r.get('submitted_wall_s') is not None]
        submitted+=rows
        for success,marker in [(True,'o'),(False,'X')]:
            selected=[r for r in rows if r['outcome'] is success]
            if not selected:continue
            b.scatter([r['submitted_wall_s'] for r in selected],[r['requests'] for r in selected],s=38,marker=marker,
                      color=COLORS[j],edgecolor='white',linewidth=.6,zorder=3,
                      label=('Sol' if j==0 else 'Terra')+(' / pass' if success else ' / fail'))
            for r in selected:b.annotate(str(r['scene_seed']),(r['submitted_wall_s'],r['requests']),xytext=(4,4),
                                         textcoords='offset points',fontsize=6,color=COLORS[j])
    b.set(xlabel='Submitted wall time (s)',ylabel='Policy calls')
    b.set_title('B  Observed time and calls',loc='left',fontweight='bold',fontsize=8.5,y=1.17,pad=0)
    b.grid(alpha=.13);b.set_axisbelow(True)
    if submitted:
        times=[r['submitted_wall_s'] for r in submitted];calls=[r['requests'] for r in submitted]
        b.set_xlim(max(0,min(times)-30),max(times)+45);b.set_ylim(max(0,min(calls)-8),max(calls)+10)
        b.legend(loc='upper left',fontsize=6,frameon=False)
    else:
        b.set(xlim=(0,360),ylim=(0,80));b.text(.5,.5,'No submitted timing yet',ha='center',transform=b.transAxes,color='#687b89',fontsize=7)
    not_timed=len(data['attempts'])-len(submitted)
    if not_timed:b.text(.02,.02,f'{not_timed} completed attempt(s) without submitted time',transform=b.transAxes,fontsize=5.5,color='#687b89')
    if preview:
        fig.suptitle(f"PRIVATE PREVIEW - {data['completed_cells']}/{data['planned_cells']} completed; unfinished cells blank",
                     fontsize=8,color='#a45a37',fontweight='bold',y=1.03)
    fig.tight_layout(pad=.7,w_pad=1.8)
    image=destination/'serial-scientific-results.png' if preview else ROOT/'dist/media/serial-scientific-results.png'
    fig.savefig(image,dpi=220,bbox_inches='tight')
    if not preview:fig.savefig(destination/'serial_results.pdf',bbox_inches='tight')
    plt.close(fig)
    if not preview:
        generated=ROOT/'paper/generated';generated.mkdir(parents=True,exist_ok=True)
        scored=[r for r in data['attempts'] if r['status']!='infrastructure_error']
        observed=[r for r in data['attempts'] if r.get('serial_procedure')]
        macros={'SerialTrials':len(data['attempts']),'SerialScored':len(scored),'SerialInfra':len(data['attempts'])-len(scored),
                'SerialSuccesses':sum(r['outcome'] is True for r in scored),'SerialSubmitted':len(observed),
                'SerialRoutePasses':sum(r['serial_procedure']['route_passed'] for r in observed),
                'SerialFreshWells':sum(r['serial_procedure']['fresh_measurement_wells'] for r in observed),
                'SerialEndpointWells':sum(r['serial_procedure']['endpoint_wells'] for r in observed),'SerialObservedWells':3*len(observed)}
        slash=chr(92);(generated/'serial_counts.tex').write_text('\n'.join(slash+'newcommand{'+slash+k+'}{'+str(v)+'}' for k,v in macros.items())+'\n')
        lines=[]
        for j,model in enumerate(MODELS):
            g=next(g for g in data['groups'] if g['model_requested']==model)
            selected=[r for r in observed if r['model_requested']==model]
            n=len(selected);route=sum(r['serial_procedure']['route_passed'] for r in selected)
            fresh=sum(r['serial_procedure']['fresh_measurement_wells'] for r in selected)
            ci='--' if g['wilson95'] is None else '[%d, %d]' % tuple(round(100*v) for v in g['wilson95'])
            wall='--' if g['median_submitted_wall_s'] is None else f"{g['median_submitted_wall_s']:.2f} ({g['submitted_time_n']})"
            route_text=f'{route}/{n}' if n else '--';fresh_text=f'{fresh}/{3*n}' if n else '--'
            lines.append(f"{'Sol' if j==0 else 'Terra'} & {g['successes']}/{g['scored']} & {ci} & {route_text} & {fresh_text} & {wall} & {g['infrastructure']} "+r'\\')
        table=r'\begin{table}[h!]\centering\small'+'\n'+r'\caption{Serial-v2 cohort: seeds 401--403, 360 s/80 calls. Route/fresh-reading denominators are submitted runs/wells; completion excludes infrastructure outcomes. Wall: median (submitted $n$).}'+'\n'+r'\begin{tabular}{@{}l c c c c r c@{}}\toprule'+'\n'+r'CLI & Complete & CI (\%) & Route & Fresh wells & Wall s ($n$) & Infra\\\midrule'+'\n'+'\n'.join(lines)+'\n'+r'\bottomrule\end{tabular}\label{tab:serial}\end{table}'+'\n'
        (generated/'serial_table.tex').write_text(table)
        provenance={'schema':'skydivetolab.figure-provenance.v1','cohort':COHORT,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                    'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'image_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
                    'scope':'Reviewed actual agent attempts only; no scripted development controls; no inferred values for unfinished/infra cells.'}
        (ROOT/'dist/media/serial-scientific-results.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print(image)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--preview',action='store_true')
    build(p.parse_args().preview)
