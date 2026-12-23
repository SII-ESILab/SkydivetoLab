"""Plot reviewed browser scientific outcomes, or a private watermarked preview.

Final output uses only the complete, explicitly reviewed public snapshot. Preview
never writes paper/dist files. Missing infrastructure outcomes remain missing.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ['gpt-5.6-sol', 'gpt-5.6-terra']
COLORS = ['#2477b6', '#d67e35']


def build(preview=False):
    source = ROOT / ('research/browser-chemistry-cli-20261219-v1-results.json' if preview else 'dist/research/browser-comparison.json')
    data = json.loads(source.read_text())
    if not preview and (not data.get('complete') or not data.get('publication_reviewed') or data.get('running_attempts')):
        raise ValueError('Final figures require a complete, reviewed cohort')
    destination = ROOT / ('.local/evaluation/browser-final-figure-preview' if preview else 'paper/figures')
    destination.mkdir(parents=True, exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42,
                         'axes.spines.top':False,'axes.spines.right':False,
                         'text.color':'#253c50','axes.labelcolor':'#253c50','axes.edgecolor':'#b5c2cc'})
    fig, (a,b) = plt.subplots(1,2,figsize=(6.85,2.5),gridspec_kw={'width_ratios':[1.12,1]})
    rows = data['attempts']
    seeds = sorted({r['scene_seed'] for r in rows})
    a.axhspan(-3,3,color='#edf5ea',zorder=0)
    a.axhline(0,color='#98aa91',lw=.8,zorder=1)
    for j,model in enumerate(MODELS):
        for task,marker,offset in [('quantify','o',-.055),('recovery','^',.055)]:
            selected=[r for r in rows if r['model_requested']==model and r['task_id']==task and r.get('quantitative_result',{}).get('actual_um') is not None]
            x=[seeds.index(r['scene_seed'])+(j-.5)*.26+offset for r in selected]
            y=[100*(r['quantitative_result']['submitted_um']/r['quantitative_result']['actual_um']-1) for r in selected]
            a.scatter(x,y,s=28,color=COLORS[j],marker=marker,edgecolor='white',linewidth=.5,zorder=3,
                      label=('Sol' if j==0 else 'Terra')+' / '+('quantify' if task=='quantify' else 'recovery'))
    unknown=[r for r in rows if r['task_id'] in ('quantify','recovery') and r['status']=='infrastructure_error']
    if unknown:a.text(.02,.85,f'{len(unknown)} infrastructure outcome unknown; no point',transform=a.transAxes,ha='left',va='top',fontsize=6,color='#687b89')
    a.set(xticks=range(len(seeds)),xticklabels=seeds,xlim=(-.5,len(seeds)-.5),ylim=(-3.5,3.5),yticks=[-3,0,3],xlabel='Matched simulator seed',ylabel='Signed concentration error (%)')
    a.set_title('A  Numerical accuracy',loc='left',fontweight='bold',fontsize=9)
    a.legend(loc='lower left',ncol=2,fontsize=6,frameon=False,columnspacing=.7,handletextpad=.3)
    a.text(.98,.96,'Shading: ±3% tolerance',transform=a.transAxes,ha='right',va='top',fontsize=6,color='#617a56')
    serial=[r for r in rows if r.get('dilution_wells')]
    for j,model in enumerate(MODELS):
        for wi,well in enumerate(['A1','A2','A3']):
            selected=[c['volume_ul'] for r in serial if r['model_requested']==model for c in r['dilution_wells'] if c['well']==well]
            if selected:
                offsets=np.linspace(-.045,.045,len(selected)) if len(selected)>1 else [0]
                b.scatter([wi+(j-.5)*.25+o for o in offsets],selected,s=27,color=COLORS[j],edgecolor='white',linewidth=.5,zorder=3,label=('Sol' if j==0 else 'Terra') if wi==0 else None)
    b.axhline(100,color='#8b6b46',ls='--',lw=.9,label='Required minimum')
    b.set(xticks=[0,1,2],xticklabels=['A1: 40 µM','A2: 20 µM','A3: 10 µM'],xlim=(-.5,2.5),ylim=(70,max([225]+[c['volume_ul']+25 for r in serial for c in r['dilution_wells']])),ylabel='Retained liquid volume (µL)')
    b.set_title('B  Valid dilution endpoints',loc='left',fontweight='bold',fontsize=9)
    b.legend(loc='upper left',fontsize=6,frameon=False)
    for ax in (a,b):ax.grid(axis='y',alpha=.12);ax.set_axisbelow(True)
    if preview:fig.suptitle(f"PRIVATE PREVIEW · {data['completed_cells']}/{data['planned_cells']} completed",fontsize=9,color='#b05d39',fontweight='bold')
    fig.tight_layout(pad=.7,w_pad=1.3)
    fig.savefig(destination/'browser_results.pdf',bbox_inches='tight')
    image=destination/'browser-scientific-results.png' if preview else ROOT/'dist/media/browser-scientific-results.png'
    fig.savefig(image,dpi=220,bbox_inches='tight');plt.close(fig)
    if not preview:
        (ROOT/'paper/generated').mkdir(parents=True,exist_ok=True)
        scored=[r for r in rows if r['status']!='infrastructure_error']
        quantitative=[r['quantitative_result'] for r in rows if r.get('quantitative_result',{}).get('actual_um') is not None]
        max_error=max((100*abs(q['submitted_um']/q['actual_um']-1) for q in quantitative),default=None)
        macros={'BrowserTrials':data['completed_cells'],'BrowserScored':len(scored),
                'BrowserInfra':len(rows)-len(scored),'BrowserSuccesses':sum(r['outcome'] is True for r in scored),
                'BrowserQuantitativeN':len(quantitative),'BrowserMaxErrorPercent':'--' if max_error is None else f'{max_error:.3f}'}
        slash=chr(92)
        (ROOT/'paper/generated/browser_counts.tex').write_text('\n'.join(slash+'newcommand{'+slash+k+'}{'+str(v)+'}' for k,v in macros.items())+'\n')
        lines=[]
        for task,title in [('quantify','Concentration'),('dilution','Dilution'),('recovery','Recovery')]:
            for j,model in enumerate(MODELS):
                g=next(g for g in data['groups'] if g['task_id']==task and g['model_requested']==model)
                time='--' if g['median_submitted_wall_s'] is None else f"{g['median_submitted_wall_s']:.2f} ({g['submitted_time_n']})"
                ci='--' if g['wilson95'] is None else '[%d, %d]' % tuple(round(100*v) for v in g['wilson95'])
                calls='--' if g['median_policy_calls'] is None else f"{g['median_policy_calls']:g}"
                lines.append(f"{title if j==0 else ''} & {'Sol' if j==0 else 'Terra'} & {g['successes']}/{g['scored']} & {ci} & {time} & {calls} & {g['infrastructure']} "+r'\\')
        table=r'\begin{table}[h!]\centering\small'+'\n'+r'\caption{Independent browser simulations: one attempt per seed (301--303) and requested CLI model, 360 s/80 calls. Wilson intervals exclude unknown infrastructure outcomes (Infra). Wall/call entries are medians; wall spans client-page start to submission, with submitted counts in parentheses.}'+'\n'+r'\begin{tabularx}{\linewidth}{@{}X l c c r r r@{}}\toprule'+'\n'+r'Task & CLI & Passed & CI (\%) & Wall s ($n$) & Calls & Infra\\\midrule'+'\n'+'\n'.join(lines)+'\n'+r'\bottomrule\end{tabularx}\label{tab:browser}\end{table}'+'\n'
        (ROOT/'paper/generated/browser_table.tex').write_text(table)
    print(image)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--preview',action='store_true')
    build(parser.parse_args().preview)
