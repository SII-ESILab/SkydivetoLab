"""Private, watermarked scientific-result preview. Never writes paper/dist files."""
import json
from pathlib import Path
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'research/browser-chemistry-cli-20261219-v1-results.json').read_text())
rows=data['attempts'];models=['gpt-5.6-sol','gpt-5.6-terra'];colors=['#2477b6','#d67e35']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.labelcolor':'#253c50','text.color':'#253c50','axes.edgecolor':'#b6c2cc','savefig.facecolor':'white'})
fig,axes=plt.subplots(1,3,figsize=(13.0,4.0),gridspec_kw={'width_ratios':[1.25,1,1.1]})
ax=axes[0];ticks=[];labels=[]
for i,task in enumerate(['quantify','dilution','recovery']):
 for j,model in enumerate(models):
  y=i*2.5+j;cells=[r for r in rows if r['task_id']==task and r['model_requested']==model]
  group=next((g for g in data['groups'] if g['task_id']==task and g['model_requested']==model),None)
  ticks.append(y);labels.append({'quantify':'Quantification','dilution':'Serial dilution','recovery':'Fault recovery'}[task]+' / '+('Sol' if j==0 else 'Terra'))
  if group and group['scored']:
   rate=100*group['success_rate'];lo,hi=[100*v for v in group['wilson95']]
   ax.errorbar(rate,y,xerr=[[rate-lo],[hi-rate]],fmt='o',color=colors[j],capsize=3,markersize=6)
   ax.text(107,y,f"{group['successes']}/{group['scored']}"+(f" +{group['infrastructure']} infra" if group['infrastructure'] else ''),va='center',fontsize=8)
  else:ax.text(0,y,'No scored result'+(f" ({group['infrastructure']} infra)" if group else ''),va='center',fontsize=8,color='#73818d')
ax.set(yticks=ticks,yticklabels=labels,xlim=(-5,152),xticks=[0,50,100],xlabel='Passed declared task checks (%)',title='A  Completion and coverage');ax.set_ylim(6.7,-.7);ax.grid(axis='x',alpha=.15)
ax=axes[1];quant=[r for r in rows if r.get('quantitative_result',{}).get('actual_um') is not None]
values=[r['quantitative_result'][k] for r in quant for k in ['actual_um','submitted_um']]
low=min([70]+values)*.94;high=max([180]+values)*1.05;x=np.array([low,high])
ax.fill_between(x,.97*x,1.03*x,color='#e9f2e8',label='±3% tolerance');ax.plot(x,x,color='#91a58c',lw=1)
for j,model in enumerate(models):
 for task,marker in [('quantify','o'),('recovery','^')]:
  selected=[r for r in quant if r['model_requested']==model and r['task_id']==task]
  if selected:ax.scatter([r['quantitative_result']['actual_um'] for r in selected],[r['quantitative_result']['submitted_um'] for r in selected],color=colors[j],marker=marker,s=38,edgecolor='white',linewidth=.6,label=('Sol' if j==0 else 'Terra')+' / '+('quantify' if task=='quantify' else 'recovery'),zorder=3)
ax.set(xlim=(low,high),ylim=(low,high),xlabel='Simulator ground truth (µM)',ylabel='Submitted original concentration (µM)',title='B  Quantitative accuracy');ax.set_aspect('equal');ax.legend(loc='upper left',fontsize=7,frameon=False);ax.grid(alpha=.12)
ax=axes[2];serial=[r for r in rows if r.get('dilution_wells')]
for j,model in enumerate(models):
 for wi,well in enumerate(['A1','A2','A3']):
  vals=[c['volume_ul'] for r in serial if r['model_requested']==model for c in r['dilution_wells'] if c['well']==well]
  if vals:
   center=wi+(j-.5)*.25
   offsets=np.linspace(-.04,.04,len(vals)) if len(vals)>1 else [0]
   ax.scatter([center+v for v in offsets],vals,s=35,color=colors[j],alpha=.8,label=('Sol' if j==0 else 'Terra') if wi==0 else None)
ax.axhline(100,color='#8b6b46',ls='--',lw=1,label='100 µL minimum');ax.set(xticks=[0,1,2],xticklabels=['A1: 40 µM','A2: 20 µM','A3: 10 µM'],xlim=(-.5,2.5),ylim=(0,max([225]+[c['volume_ul']+25 for r in serial for c in r['dilution_wells']])),ylabel='Final retained volume (µL)',title='C  Dilution workflow constraints');ax.legend(fontsize=7,frameon=False);ax.grid(axis='y',alpha=.12)
fig.suptitle(f"INCOMPLETE · PRIVATE PREVIEW · {data['completed_cells']}/{data['planned_cells']} completed cells",fontweight='bold',color='#b05d39',y=1.02)
fig.text(.5,-.04,'Requested CLI identifiers; 95% Wilson intervals conditional on scored outcomes. Unknown infrastructure outcomes retained. Not a held-out or randomized comparison.',ha='center',fontsize=8,color='#687b89')
fig.tight_layout();out=ROOT/'.local/evaluation/browser-figures-preview';out.mkdir(parents=True,exist_ok=True)
fig.savefig(out/'scientific-results-preview.png',dpi=180,bbox_inches='tight');plt.close(fig)
print(str(out/'scientific-results-preview.png'))
