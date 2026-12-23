"""Draw the frozen planner/worker protocol; a method schematic, not results."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build():
    master_path=ROOT/'docs/evaluation/serial-planning-cli-20261219-v1.json'
    master=json.loads(master_path.read_text());plans=[]
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    for cohort,digest in master['cohort_plan_sha256'].items():
        file=ROOT/'docs/evaluation'/f'{cohort}.json'
        if sha(file)!=digest:raise ValueError('Frozen protocol changed')
        plans.append(json.loads(file.read_text()))
    if len(plans)!=2 or any(p['budget_s']!=480 or p['max_requests']!=100 for p in plans):raise ValueError('Unexpected shared budget')
    if sorted(p['planning_interval'] for p in plans)!=[0,8]:raise ValueError('Unexpected planning schedule')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
    plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'svg.fonttype':'none','font.size':7})
    fig,ax=plt.subplots(figsize=(6.85,2.85));fig.patch.set_facecolor('white');ax.set(xlim=(0,12),ylim=(0,5));ax.axis('off')
    ink='#253c50';blue='#e7f0f7';orange='#fbefde';line='#8598a7'
    def box(x,y,w,h,title,subtitle,color):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.06,rounding_size=0.10',facecolor=color,edgecolor='#c3cfd7',linewidth=.7))
        ax.text(x+w/2,y+h*.70,title,ha='center',va='center',fontsize=7.4,fontweight='bold',color=ink)
        ax.text(x+w/2,y+h*.28,subtitle,ha='center',va='center',fontsize=6.0,color=ink,linespacing=1.3)
    def arrow(a,b,color=line):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=8,color=color,linewidth=.9,connectionstyle='arc3'))
    ax.text(.05,4.75,'Same task, input driver and requested model; distinct trial conversations',fontsize=8.4,fontweight='bold',color=ink)
    ax.text(.05,4.35,'DIRECT',fontsize=6.8,fontweight='bold',color='#397da8')
    box(.12,3.05,2.05,1.00,'Current screenshot','Visible objective\n+ recent UI actions', '#f2f5f7')
    box(3.18,3.05,2.65,1.00,'Action worker','Persistent conversation\nOne allowed JSON action',blue)
    box(7.50,3.05,2.55,1.00,'Laboratory UI','Ordinary input only\nNo DOM or evaluator state','#eef4f0')
    arrow((2.24,3.55),(3.10,3.55));arrow((5.90,3.55),(7.43,3.55))
    ax.text(6.63,3.80,'Action',ha='center',fontsize=6.2,color=ink)
    ax.text(.05,2.65,'PLAN + ACT',fontsize=6.8,fontweight='bold',color='#b1732e')
    box(.12,1.25,2.05,1.00,'Current screenshot','Same visible objective\n+ recent UI actions','#f2f5f7')
    box(3.18,1.25,2.65,1.00,'Separate planner','Initial plan; then every\n8 dispatched UI actions',orange)
    box(7.50,1.25,2.55,1.00,'Action worker','Persistent conversation\n+ latest valid plan',blue)
    arrow((2.24,1.75),(3.10,1.75),color='#c59151');arrow((5.90,1.75),(7.43,1.75),color='#c59151')
    ax.text(6.63,2.00,'Short plan',ha='center',fontsize=6.2,color=ink)
    ax.plot([1.15,1.15,8.77],[1.18,.91,.91],color=line,linewidth=.8)
    arrow((8.77,.91),(8.77,1.18));ax.text(4.92,.69,'Current screenshot also goes directly to the worker',ha='center',fontsize=5.9,color=ink)
    ax.plot([10.12,11.60,11.60,8.77],[1.75,1.75,2.48,2.48],color=line,linewidth=.9)
    arrow((8.77,2.48),(8.77,2.98));ax.text(10.72,2.00,'UI action',ha='center',fontsize=6.2,color=ink)
    ax.text(11.12,3.62,'480 s\n100 calls',ha='center',va='center',fontsize=7.4,fontweight='bold',color=ink)
    ax.text(11.12,3.08,'per trial',ha='center',fontsize=6,color=ink)
    ax.text(10.80,2.71,'Planner calls count',ha='center',fontsize=6.0,color='#a36e2e',fontweight='bold')
    ax.text(.10,.17,'Shared stop budget includes planning, input actions and waits. No native tools, skill library or online evolution.',fontsize=6.0,color='#657b8b')
    fig.tight_layout(pad=.25)
    destination=ROOT/'.local/public-staging/planning-protocol';destination.mkdir(parents=True,exist_ok=True)
    for suffix in ['png','pdf','svg']:fig.savefig(destination/f'planning-protocol.{suffix}',dpi=220,bbox_inches='tight')
    plt.close(fig)
    (destination/'planning-protocol.json').write_text(json.dumps({'schema':'skydivetolab.protocol-figure.v1','kind':'method schematic, not empirical results',
        'master_plan_sha256':sha(master_path),'cohort_plan_sha256':master['cohort_plan_sha256'],'generator_sha256':sha(Path(__file__)),
        'files_sha256':{p.name:sha(p) for p in destination.iterdir() if p.suffix in ['.png','.pdf','.svg']}},indent=2)+'\n')
    print(destination/'planning-protocol.png')


if __name__=='__main__':build()
