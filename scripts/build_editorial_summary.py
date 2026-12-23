"""Curate existing public studies into purposeful tables and figures; no new trials."""
from pathlib import Path
import json,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
INK='#20394F';BLUE='#3278AE';TEAL='#58A99A';GREY='#C5D0DA';MUTED='#687C8C'

def main():
 files=['model-comparison.json','calibration-memory-comparison.json','serial-planning-comparison.json','serial-flex-planning-comparison.json','xrd-resource-comparison.json']
 data={n:json.loads((ROOT/'dist/research'/n).read_text()) for n in files}
 assert data[files[0]]['preview'] is False
 for n in files[1:-1]:assert data[n]['complete'] and data[n]['publication_reviewed']
 assert data[files[-1]]['complete'] and data[files[-1]]['publication_ready']
 systems=['skydive','gpt-5.6-sol','gpt-5.6-terra'];tasks=['eds-point','eds-area-maps','sem-scan','xrd-scan']
 rows=data[files[0]]['rows'];primary=[]
 for model in systems:
  rr=[next(x for x in rows if x['system']==model and x['task_id']==t) for t in tasks]
  primary.append({'system':model,'tasks':rr,'infrastructure_unknown':sum(x['infrastructure_errors'] for x in rr)})
 studies=[]
 for n,title,budget in [(files[1],'Calibration · operational note','480 s / 100 requests'),(files[2],'Fixed serial route · separate planner','480 s / 100 requests'),(files[3],'Variable serial route · separate planner','480 s / 100 requests'),(files[4],'XRD · source-skill query component','180 s / 40 requests')]:
  gs=[]
  for model in systems[1:]:
   for cond in ['direct','augmented']:
    if n!=files[-1]:
     key='direct' if cond=='direct' else 'memory' if n==files[1] else 'plan-act'
     candidates=[x for x in data[n]['groups'] if x['model_requested']==model and x['condition']==key]
     if not candidates and key=='plan-act':candidates=[x for x in data[n]['groups'] if x['model_requested']==model and x['condition']=='planning']
     assert len(candidates)==1,(n,key,data[n]['groups']);g=candidates[0]
     gs.append(dict(model=model,condition=cond,successes=g['successes'],scored=g['scored'],unknown=g['infrastructure'],time_s=g['median_submitted_wall_s'],time_n=g['submitted_time_n'],calls=g['median_policy_calls'],calls_denominator='scored attempts',reads=None))
    else:
     key='codex-session-screen-json-v2' if cond=='direct' else 'codex-session-resource-library-v1';g=next(x for x in data[n]['groups'] if x['model_requested']==model and x['agent_method']==key)
     gs.append(dict(model=model,condition=cond,successes=g['successes'],scored=g['scored_attempts'],unknown=g['infrastructure_unknown'],time_s=g['median_submitted_wall_s'],time_n=g['scored_attempts'],calls=g['median_policy_requests_all_attempts'],calls_denominator='all starts',reads=g['completed_document_reads'] if cond=='augmented' else None))
  studies.append(dict(title=title,source=n,budget=budget,rows=gs))
 summary=dict(schema='skydivetolab.curated-results.v1',new_agent_trials=0,primary=primary,studies=studies,input_sha256={n:hashlib.sha256((ROOT/'dist/research'/n).read_bytes()).hexdigest() for n in files},scope='Presentation-only selection of unchanged public results. No cross-study pooling, causal ranking or model-identity verification.')
 out=ROOT/'paper/figures';out.mkdir(parents=True,exist_ok=True);gen=ROOT/'paper/generated'
 (ROOT/'dist/research/curated-results.json').write_text(json.dumps(summary,indent=2)+'\n')
 # One cross-task primary table, organized by task columns and system rows.
 tex=[r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}l*{4}{rr}r@{}}\toprule',r'& \multicolumn{2}{c}{EDS point} & \multicolumn{2}{c}{EDS area} & \multicolumn{2}{c}{SEM scan} & \multicolumn{2}{c}{XRD scan} & \\',r'\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}',r'System & Pass & s & Pass & s & Pass & s & Pass & s & U \\\midrule']
 for row,label in zip(primary,['Skydive / Freefall','CLI / Sol (requested)','CLI / Terra (requested)']):
  cells=[label]
  for g in row['tasks']:cells.extend([f"{g['successes']}/{g['scored_attempts']}",f"{g['median_submitted_wall_s']:.1f}"])
  cells.append(str(row['infrastructure_unknown']));tex.append(' & '.join(cells)+r' \\')
 tex.extend([r'\bottomrule\end{tabular*}']);(gen/'curated_system_table.tex').write_text('\n'.join(tex)+'\n')
 tex=[r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrrr@{}}\toprule',r'CLI label & Method & Pass / scored & U & Time (s) & Requests & Reads \\\midrule']
 for study in studies:
  tex.append(r'\rowcolor[HTML]{EEF3F6}\multicolumn{7}{@{}l}{\textbf{'+study['title'].replace('·','--')+'; '+study['budget']+r'}} \\')
  for g in study['rows']:
   method='Direct' if g['condition']=='direct' else 'Note' if study is studies[0] else 'Query enabled' if study is studies[-1] else 'Plan + act'
   cells=[g['model'].split('-')[-1].title(),method,f"{g['successes']}/{g['scored']}",str(g['unknown']),f"{g['time_s']:.1f}",f"{g['calls']:g}",'--' if g['reads'] is None else str(g['reads'])]
   tex.append(' & '.join(cells)+r' \\')
  tex.append(r'\addlinespace[5pt]')
 tex.append(r'\bottomrule\end{tabular*}');(gen/'curated_method_table.tex').write_text('\n'.join(tex)+'\n')
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.labelsize':10,'axes.titlesize':12,'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':MUTED,'pdf.fonttype':42,'svg.fonttype':'none'})
 # A single clear efficiency figure answers one question, with denominators visible.
 fig,axes=plt.subplots(1,3,figsize=(10.8,3.7));fig.subplots_adjust(left=.06,right=.99,bottom=.19,top=.79,wspace=.32)
 for ax,study,label in zip(axes,studies[:3],['(a) Calibration','(b) Fixed serial route','(c) Variable serial route']):
  direct=[g for g in study['rows'] if g['condition']=='direct'];aug=[g for g in study['rows'] if g['condition']=='augmented'];xs=[0,1]
  for offset,rs,color in [(-.19,direct,GREY),(.19,aug,TEAL)]:
   bars=ax.bar([x+offset for x in xs],[g['time_s'] for g in rs],width=.32,color=color,zorder=3)
   for bar,g in zip(bars,rs):ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+9,f"{g['time_s']:.0f}",ha='center',fontsize=10,weight='bold')
  ax.set_xticks(xs,['Sol','Terra']);ax.set_ylim(0,480);ax.set_yticks([0,120,240,360,480]);ax.set_title(label,loc='left',weight='bold',pad=16);ax.set_axisbelow(True);ax.grid(axis='y',color='#E8EEF2');ax.spines[['top','right','left']].set_visible(False);ax.spines['bottom'].set_color('#BFCBD4');ax.tick_params(axis='both',length=0,pad=7)
  if ax is axes[0]:ax.set_ylabel('Submitted wall time · median (s)')
  for x,a,b in zip(xs,direct,aug):ax.text(x,-.20*480,f"n={a['time_n']} / {b['time_n']}",ha='center',fontsize=9,color=MUTED)
 fig.legend([plt.Rectangle((0,0),1,1,color=GREY),plt.Rectangle((0,0),1,1,color=TEAL)],['Direct','Note (a) / planner (b,c)'],loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(.53,1),fontsize=11)
 for ext in ['png','pdf','svg']:fig.savefig(out/f'curated_efficiency.{ext}',dpi=260,bbox_inches='tight',facecolor='white');plt.close(fig) if ext=='svg' else None
 # Replace the configured-coverage table with four visual task families.
 fig=plt.figure(figsize=(10.8,3.9),facecolor='white')
 families=[('4','ORIGINAL ROBOT TASKS','AutoBio','Grasp · transfer · coordinate','cap-removal-motion-preview.jpg','#E7F2EF'),('7','INSTRUMENT WORKFLOWS','LabOSBench','Prepare · acquire · save','eds-area-maps-preview.jpg','#E8EFF7'),('3','LOCAL TASK PORTS','LabUtopia / Labimus','Pick · transport · prepare','beaker-transport-preview.jpg','#F4EDE3'),('6','BROWSER EXPERIMENTS','Independent simulation','Measure · calibrate · dilute','calibration-replay-poster.svg','#F0EDF7')]
 for i,(count,title,source,verbs,img,bg) in enumerate(families):
  x=.01+i*.25;ax=fig.add_axes([x,.03,.23,.94]);ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off');ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=0,rounding_size=.025',facecolor=bg,edgecolor='none'))
  ax.text(.07,.9,count,fontsize=29,weight='bold');ax.text(.07,.79,title,fontsize=9,weight='bold');ax.text(.07,.7,source,fontsize=10,color=MUTED)
  if img.endswith('.svg'):
   # Vector sketch authored for the task inventory, not a task screenshot.
   for xx,hh in [(.2,.21),(.45,.15),(.7,.095)]:
    ax.add_patch(plt.Rectangle((xx,.28),.13,.3,fill=False,edgecolor='#8193A4',lw=1.2));ax.add_patch(plt.Rectangle((xx,.28),.13,hh,color='#9CC7D4'))
   ax.text(.5,.21,'Numerical browser simulation',ha='center',fontsize=8,color=MUTED)
  else:
   pic=fig.add_axes([x+.014,.245,.202,.37]);pic.imshow(Image.open(ROOT/'dist/media'/img));pic.axis('off')
  ax.text(.07,.09,verbs,fontsize=9)
 for ext in ['png','pdf','svg']:fig.savefig(out/f'task_families.{ext}',dpi=260,bbox_inches='tight',facecolor='white');plt.close(fig) if ext=='svg' else None
 for name in ['curated_efficiency','task_families']:shutil_copy(out/f'{name}.png',ROOT/f'dist/media/{name}.png')
 (out/'editorial_provenance.json').write_text(json.dumps({'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'inputs':summary['input_sha256'],'no_new_trials':True},indent=2)+'\n')
 print('Curated public tables, task-family inventory and single-purpose efficiency figure generated')

def shutil_copy(a,b):
 import shutil;shutil.copy2(a,b)
if __name__=='__main__':main()
