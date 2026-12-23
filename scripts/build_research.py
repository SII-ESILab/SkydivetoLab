"""Build a public prospective-results snapshot and paper figures from run records.

Never copies credentials, raw client traces, browser profiles or private paths.
Historical selected demos stay separate from the prospective cohort.
"""
import hashlib,json,math,pathlib,statistics,subprocess
from collections import defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
DIST=ROOT/'dist';PAPER=ROOT/'paper';OUT=DIST/'research'
NAMES={'eds-point':'EDS point analysis','eds-maps':'EDS maps [invalid task]','eds-area-maps':'EDS area composite','sem-prepare':'SEM preparation','sem-scan':'SEM full acquisition','xrd-prepare':'XRD preparation','xrd-scan':'XRD full acquisition'}

def wilson(k,n):
    if not n:return None
    z=1.959963984540054;p=k/n;den=1+z*z/n
    mid=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,mid-half),min(1,mid+half)]

def build_data():
    OUT.mkdir(exist_ok=True);attempts=[];groups=defaultdict(list)
    index=json.loads((DIST/'records/index.json').read_text())
    for file in sorted((ROOT/'evidence/private/batch').glob('*/attempt.json')):
        raw=json.loads(file.read_text())
        if raw['status'] in ['starting','running']:continue
        row={k:raw.get(k) for k in ['attempt_id','task_id','repeat','scene_seed','budget_s','guidance','guidance_sha256','prompt_sha256','service','client','client_version','model_id','status','started_at','outcome','human_interventions','error_type']}
        row['cohort']=raw.get('cohort','prospective-20261218');row['task_validity']='invalid_task_definition' if raw['task_id']=='eds-maps' else 'active';row['record_url']=None;row['wall_s']=None;row['clicks']=None;row['check_fraction']=None;row['logging_version']='final-document-v1'
        if raw['record']:
            record=json.loads((file.parent/raw['record']).read_text())
            record['metadata']['operator']='Skydive / Freefall 0.4.2 (prospective)'
            record['metadata']['cohort']=row['cohort']
            if row['task_validity']!='active':record['evaluation_notes']['task_validity']='invalid_task_definition';record['evaluation_notes']['audit_reference']='docs/evaluation/EDS_AUDIT_20261219.md'
            if not record.get('logging_version'):
                record['evaluation_notes']['event_logging_scope']='Final iframe document only; page reload may reset both event log and upstream checks'
                if record['task_id']=='eds-maps':record['evaluation_notes']['input_counts_reliable']=False
            row['logging_version']=record.get('logging_version','final-document-v1')
            name='prospective-'+raw['attempt_id']+'.json'
            data=json.dumps(record,indent=2,ensure_ascii=False)+'\n'
            (ROOT/'evidence'/name).write_text(data);(DIST/'records'/name).write_text(data)
            url='./records/'+name
            if url not in index['records']:index['records'].append(url)
            row.update(record_url=url,record_sha256=hashlib.sha256(data.encode()).hexdigest(),wall_s=record['wall_s'],clicks=sum(e['type']=='click' for e in record['events']),check_fraction=len(record['evaluation']['passed'])/len(record['evaluation']['required']))
        if row['task_id']=='eds-maps' and row['logging_version']=='final-document-v1':row['clicks']=None
        attempts.append(row)
        if row['status']!='infrastructure_error':groups[(row['task_id'],row['guidance'],row['budget_s'],row['logging_version'],row['cohort'])].append(row)
    (DIST/'records/index.json').write_text(json.dumps(index,indent=2)+'\n')
    rows=[]
    for (task,guidance,budget,logging,cohort),runs in groups.items():
        n=len(runs);k=sum(r['outcome'] is True for r in runs)
        rows.append({'task_id':task,'name':NAMES.get(task,task),'cohort':cohort,'task_validity':runs[0]['task_validity'],'logging_version':logging,'guidance':guidance,'budget_s':budget,'attempts':n,'successes':k,'success_rate':k/n,'wilson95':wilson(k,n),'mean_check_fraction':statistics.mean(r['check_fraction'] or 0 for r in runs),'median_wall_s':statistics.median(r['wall_s'] for r in runs) if all(r['wall_s'] is not None for r in runs) else None,'median_clicks':None if task=='eds-maps' and logging=='final-document-v1' else statistics.median(r['clicks'] for r in runs) if all(r['clicks'] is not None for r in runs) else None})
    robot_attempts=[]
    for file in sorted((ROOT/'evidence/private/native-batch').glob('*/attempt.json')):
        row=json.loads(file.read_text())
        if row['status'] in ['starting','running']:continue
        raw=json.loads((file.parent/'record.json').read_text()) if row.get('record') else None
        public={k:row.get(k) for k in ['attempt_id','task_id','seed','budget_s','guidance','status','outcome','human_interventions']}
        public['cohort']=raw.get('metadata',{}).get('cohort','prospective-20261218') if raw else row.get('cohort')
        if raw:
            raw['attempt_status']=row['status']
            name='prospective-'+row['attempt_id']+'.json';text=json.dumps(raw,indent=2)+'\n'
            (ROOT/'evidence'/name).write_text(text);(DIST/'records'/name).write_text(text)
            url='./records/'+name;public.update(record_url=url,wall_s=raw['wall_s'] if raw['sealed'] else None,observed_wall_s=raw['wall_s'],sim_s=raw['sim_s'],robot_commands=sum(e['action']!='submit' for e in raw['history']),native_success_before_submission=raw['native_success'])
            if url not in index['records']:index['records'].append(url)
        robot_attempts.append(public)
    (DIST/'records/index.json').write_text(json.dumps(index,indent=2)+'\n')
    value={'schema':'skydivetolab.research-snapshot.v1','cohort':'prospective-20261218-and-20261219','frozen_at':'2026-12-19','selection':'All completed prospective attempts; infrastructure-only failures reported separately. Running attempts excluded from this snapshot.','conditions':{'service':'OpenAI Skydive','client':'Freefall 0.4.2','model_id':None,'viewport':[1280,900],'guidance':'Goal-only and exploratory static notes; visible upstream tutorial hints in both conditions','logging_caveat':'Legacy EDS mapping records reset logs on iframe reload; clicks marked missing; final checker outcome retained. cross-document-v2 preserves streamed input events and document sessions.','initialization':'Fresh browser profile and display per repetition; deterministic instrument scenes, no random scene seeds','wall_time':'Start through submitted checker result; includes loading and waits','verification':'Upstream frontend checks, browser-reported; no independent replay certification'},'groups':rows,'attempts':attempts,'robot_attempts':robot_attempts,'infrastructure_errors':sum(r['status']=='infrastructure_error' for r in attempts)}
    (OUT/'results.json').write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    (ROOT/'research/results-snapshot.json').write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
    return value

def tables(data):
    out=PAPER/'generated';out.mkdir(exist_ok=True)
    pilot=[]
    labels={'skydive-direct-pick-seed17.json':'Bottle pickup (Cartesian)','skydive-labutopia-pick-seed17.json':'Bottle pickup (skills)','skydive-beaker-transport-seed17.json':'Beaker transport (skills)','skydive-autobio-pipette-seed17.json':'Dual-arm pipetting','skydive-autobio-thermal-seed17.json':'Thermal-cycler closure','skydive-eds-point.json':'EDS point analysis'}
    for name,label in labels.items():
        r=json.loads((DIST/'records'/name).read_text());native=r['schema']=='skydive-lab.native.v1';inst='instrument-run' in r['schema']
        commands=str(sum(e['action']!='submit' for e in r['history'])) if not inst else '--'
        clicks=str(sum(e['type']=='click' for e in r['events'])) if inst else '--'
        wall=f"{r['wall_s']:.2f}" if r.get('wall_s') is not None else '--'
        sim=f"{r['sim_s']:.2f}" if r.get('sim_s') is not None else '--'
        pilot.append(f'{label} & 1 selected & Yes & {wall} & {commands} & {clicks} & {sim} \\\\')
    (out/'pilot_table.tex').write_text('\\begin{table}[h!]\\centering\\small\n\\caption{Historical selected demonstrations (one per task/interface). Dashes are unmeasured.}\n\\begin{tabular}{@{}l l l r r r r@{}}\\toprule\nTask/interface & Runs & Passed & Wall (s) & Cmds & Clicks & Sim. (s)\\\\\\midrule\n'+'\n'.join(pilot)+'\n\\bottomrule\\end{tabular}\\end{table}\n')
    lines=[]
    for r in data['groups']:
        if r.get('task_validity')=='invalid_task_definition':continue
        lo,hi=r['wilson95'];wall='--' if r['median_wall_s'] is None else f"{r['median_wall_s']:.2f}"
        lines.append(f"{r['name']} ({'notes' if r['guidance']=='static-notes' else 'goal'}{' / Dec19' if r.get('cohort')=='comparison-20261219-screen-v1' else ' / v2' if r.get('logging_version')=='cross-document-v2' else ''}) & {r['successes']}/{r['attempts']} & [{100*lo:.1f}, {100*hi:.1f}] & {100*r['mean_check_fraction']:.1f} & {wall} & {r['median_clicks'] if r['median_clicks'] is not None else '--'} \\\\")
    (out/'batch_table.tex').write_text('\\begin{table}[h!]\\centering\\small\n\\caption{Prospective instrument batch: goal-only and static notes, both with visible tutorial hints. CI: 95\\% Wilson interval; checks: mean fraction passed.}\n\\begin{tabular}{@{}l c c r r r@{}}\\toprule\nTask & Passed/attempts & CI (\\%) & Checks (\\%) & Wall med. (s) & Clicks med.\\\\\\midrule\n'+'\n'.join(lines)+'\n\\bottomrule\\end{tabular}\n\\end{table}\n'+r"\small Seven retired EDS-map attempts are retained for audit and excluded from this comparison.\normalsize"+'\n'+f"\\small Infrastructure-only failures: {data['infrastructure_errors']}; excluded from task-success denominators and retained in the attempt manifest.\\normalsize\n")


    robot_lines=[]
    robot_names={'autobio-tube_transfer':'Tube transfer','autobio-screw_loosen':'Cap removal'}
    for run in data.get('robot_attempts',[]):
        wall='--' if run.get('wall_s') is None else f"{run['wall_s']:.2f}"
        outcome='Passed' if run['outcome'] else 'Unsubmitted' if run['status']=='unsubmitted' else 'Failed'
        robot_lines.append(f"{robot_names.get(run['task_id'],run['task_id'])} & {run['seed']} & {outcome} & {run['robot_commands']} & {wall} & {run['sim_s']:.2f} " + r"\\")
    if robot_lines:
        (out/'robot_table.tex').write_text(r"\begin{table}[h!]\centering\small"+'\n'+r"\caption{Original AutoBio tasks: all prespecified evaluation attempts. Wall time is reset to submit; an unsubmitted run has no completion wall time.}"+'\n'+r"\begin{tabular}{@{}l l l r r r@{}}\toprule"+'\n'+r"Task & Seed & Outcome & Commands & Wall (s) & Sim. (s)\\\midrule"+'\n'+'\n'.join(robot_lines)+'\n'+r"\bottomrule\end{tabular}\end{table}"+'\n')

def figures(data):
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
    from PIL import Image
    import imageio_ffmpeg
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#172e45','text.color':'#172e45'})
    f=PAPER/'figures';f.mkdir(exist_ok=True)
    fig,ax=plt.subplots(figsize=(10,2.65));ax.set(xlim=(0,10),ylim=(0,2.65));ax.axis('off')
    boxes=[(.05,.7,1.9,1.25,'Screen agent','Screenshots\nMouse / keyboard','#E3F3F0'),(2.55,1.7,3,.68,'Robot skills / XYZ','Original physics or local task port','#E8F0FB'),(2.55,.87,3,.68,'Instrument controls','Original frontend + selected checks','#E8F0FB'),(2.55,.04,3,.68,'Browser experiments','Independent task simulation','#E8F0FB'),(6.25,.7,3.65,1.25,'Evidence + evaluation','Checks · wall time · actions\nRecord JSON + original screen video','#FAEFE1')]
    for x,y,w,h,title,body,color in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.04,rounding_size=.10',facecolor=color,edgecolor='none'))
        ax.text(x+.13,y+h-.2,title,weight='bold',va='top',fontsize=10);ax.text(x+.13,y+.15,body,fontsize=8.5,va='bottom')
    for y in [2.04,1.21,.38]:
        ax.add_patch(FancyArrowPatch((2,1.3),(2.45,y),arrowstyle='-|>',mutation_scale=12,color='#478B93'))
        ax.add_patch(FancyArrowPatch((5.63,y),(6.14,1.3),arrowstyle='-|>',mutation_scale=12,color='#478B93'))
    ax.text(5,.0,'',ha='center');fig.tight_layout(pad=.3);fig.savefig(f/'overview.pdf',bbox_inches='tight');plt.close(fig)
    images=[('Dual-arm pipetting',DIST/'media/dual-arm-pipetting-preview.jpg'),('Thermal-cycler lid',DIST/'media/thermal-cycler-preview.jpg'),('Bottle pickup · local port',DIST/'media/bottle-pickup-preview.jpg'),('Beaker transport · local port',DIST/'media/beaker-transport-preview.jpg'),('Tube transfer · reference',DIST/'media/tube-transfer-reference.jpg'),('EDS point analysis',DIST/'media/skydive-eds-preview.jpg')]
    fig,axes=plt.subplots(2,3,figsize=(10,4.4))
    for ax,(name,p) in zip(axes.flat,images):
        if p.exists():ax.imshow(Image.open(p))
        ax.set_title(name,loc='left',fontsize=10,pad=5);ax.axis('off')
    fig.tight_layout(pad=.5);fig.savefig(f/'tasks.pdf',bbox_inches='tight',dpi=200);plt.close(fig)
    rows=[r for r in data['groups'] if r.get('task_validity')!='invalid_task_definition'];fig,(a,b)=plt.subplots(1,2,figsize=(10,max(3.0,len(rows)*.35)),gridspec_kw={'width_ratios':[1.3,1]})
    labels=[r['name'].replace('full acquisition','full scan')+(' + notes' if r['guidance']=='static-notes' else '')+(' · Dec19' if r.get('cohort')=='comparison-20261219-screen-v1' else '') for r in rows];ys=list(range(len(rows)))
    a.barh(ys,[r['success_rate']*100 for r in rows],color='#148E91',height=.55)
    for y,r in zip(ys,rows):
        lo,hi=r['wilson95'];a.plot([100*lo,100*hi],[y,y],color='#172e45',linewidth=1.5);a.text(103,y,f"{r['successes']}/{r['attempts']}",va='center',fontsize=8)
    a.set(yticks=ys,yticklabels=labels,xlim=(0,118),xlabel='Completion (%)',xticks=[0,50,100]);a.invert_yaxis();a.set_title('A  Completion with 95% intervals',loc='left',weight='bold',fontsize=10)
    for y,r in zip(ys,rows):
        if r['median_wall_s'] is not None:b.barh(y,r['median_wall_s'],color='#D79444',height=.55)
    b.set(yticks=ys,yticklabels=[],xlabel='Median Start → Submit (s)');b.invert_yaxis();b.set_title('B  Task wall time',loc='left',weight='bold',fontsize=10)
    fig.tight_layout();fig.savefig(f/'results.pdf',bbox_inches='tight');plt.close(fig)
    # Only extract actual video frames; labels summarize exported checker evidence.
    cases=[]
    for task in ['eds-point','eds-maps']:
        candidates=[x for x in data['attempts'] if x['task_id']==task and x['record_url']]
        if not candidates:continue
        row=candidates[0];folder=ROOT/'evidence/private/batch'/row['attempt_id'];tmp=ROOT/'.local'/('paper-'+task+'.png')
        if not (folder/'screen.mp4').exists():continue
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-sseof','-3','-i',str(folder/'screen.mp4'),'-frames:v','1',str(tmp)],check=True)
        cases.append((row,tmp))
    if not cases:return
    fig,axes=plt.subplots(1,2,figsize=(10,3.0))
    for ax,(r,p) in zip(axes,cases):
        ax.imshow(Image.open(p));ax.axis('off');ax.set_title(f"{NAMES[r['task_id']]} · {'passed' if r['outcome'] else 'incomplete'}",loc='left',fontsize=10,weight='bold')
        ax.text(0,-.08,(f"{r['clicks']} instrument clicks" if r['clicks'] is not None else 'Clicks unavailable after reload')+f" · {round(100*r['check_fraction'])}% final checks · {r['wall_s']} s",transform=ax.transAxes,fontsize=8)
    fig.tight_layout();fig.savefig(f/'case_study.pdf',bbox_inches='tight',dpi=180);plt.close(fig)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--collect-private',action='store_true');a=p.parse_args()
    data=build_data() if a.collect_private else json.loads((OUT/'results.json').read_text())
    tables(data);figures(data)
    print(json.dumps({'prospective_attempts':len(data['attempts']),'groups':len(data['groups']),'infrastructure_errors':data['infrastructure_errors']}))
