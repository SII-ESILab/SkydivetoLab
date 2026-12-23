"""Reproduce a scientific source-structure figure from public construction audits.

No private files, native traces, model calls or synthetic results are required.
The figure is a diagnostic, not a controlled causal ablation or agent score.
"""
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-root',type=Path,default=ROOT/'dist/research')
    parser.add_argument('--output',type=Path,default=ROOT/'paper/figures/resource_construction_diagnostic')
    args=parser.parse_args();files=[];runs=[];diagnostics=[]
    for i in (1,2,3):
        file=args.public_root/f'sciencecua-construction-20261219-{i}.json';files.append(file)
        runs.append(json.loads(file.read_text()))
        file=args.public_root/f'sciencecua-category-diagnostic-20261219-{i}.json';files.append(file)
        diagnostics.append(json.loads(file.read_text()))
    if ([r['approved_for_evaluation'] for r in runs]!=[False,False,True]
            or [r['actual_forwarded_requests'] for r in runs]!=[14,15,13]
            or diagnostics[0]['task_category_evidence_index']!={'Provenance and attribution':['E2']}
            or diagnostics[2]['task_category_evidence_index']!={'XRD operation sequence':['E2'],'Provenance and attribution':['E3']}):
        raise ValueError('Unexpected source-bound construction audits; review before plotting')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'pdf.fonttype':42,'svg.fonttype':'none'})
    fig=plt.figure(figsize=(7.35,3.75),facecolor='white');ax=fig.add_axes((0,0,1,1));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    ink='#17364a';teal='#087d74';rust='#b54f35';muted='#526574';line='#c8d5de'
    def text(x,y,s,size=8,color=ink,ha='center',weight='normal'):
        ax.text(x,y,s,fontsize=size,color=color,ha=ha,va='center',weight=weight,linespacing=1.4)
    def box(x,y,w,h,label,color=ink,fill='white',size=7.6):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.008,rounding_size=0.012',lw=.9,ec=color,fc=fill))
        text(x+w/2,y+h/2,label,size,color)
    def arrow(a,b,color=line):
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=8,lw=.9,color=color))
    text(.035,.95,'a',10,ha='left',weight='bold');text(.25,.95,'Original resource',9.5,weight='bold')
    text(.53,.95,'b',10,ha='left',weight='bold');text(.76,.95,'One editorial chapter added',9.5,weight='bold')
    box(.095,.72,.31,.14,'Tutorial root\nE1: operation text + notice',rust,'#fff5ef')
    arrow((.25,.71),(.25,.64))
    box(.095,.50,.31,.13,'Attribution chapter · E2\nOnly allowed task category',muted,'#f5f8fa')
    text(.25,.675,'Root-direct E1 is outside all categories',6.7,rust)
    arrow((.25,.49),(.25,.42),muted)
    text(.25,.385,'Attribution-only Skill\nRetained; rejected for XRD operation',7.5,rust)
    box(.605,.75,.31,.11,'Tutorial root · E1\nNotice only',muted,'#f5f8fa')
    arrow((.69,.74),(.61,.64));arrow((.83,.74),(.895,.64))
    box(.53,.50,.22,.13,'Operation chapter · E2\nEligible task evidence',teal,'#edf8f5',7)
    box(.79,.50,.18,.13,'Attribution · E3\nPreserved',muted,'#f5f8fa',7)
    arrow((.64,.49),(.64,.42),teal)
    text(.66,.385,'Operational Skill · 6 cited steps\nFrozen for separate evaluation',7.5,teal)
    ax.plot([.045,.955],[.295,.295],color=line,lw=.8)
    cols=[.065,.205,.385,.585,.84]
    for x,s in zip(cols,['Attempt','Candidate cap','Requests / replies','Source format','Review decision']):
        text(x,.26,s,7.2,muted,weight='bold')
    for y,i in zip([.205,.15,.095],range(3)):
        r=runs[i];decision=['Irrelevant Skill','Stopped + irrelevant','Frozen for evaluation'][i]
        if i==2:ax.add_patch(FancyBboxPatch((.04,y-.024),.92,.048,boxstyle='square,pad=0',fc='#edf8f5',ec='none'))
        values=[str(i+1),str(r['candidate_limit']),f"{r['actual_forwarded_requests']} / {r['completed_requests']}",
                'Root-direct operations' if i<2 else 'Operation chapter',decision]
        for x,s in zip(cols,values):text(x,y,s,7.2,teal if i==2 else ink)
    text(.5,.028,'Same seven instructions and attribution preserved; evidence IDs are local to each run.\nPost-hoc construction development, not a causal ablation or agent score.',6.3,muted)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    for suffix in ('.png','.pdf','.svg'):fig.savefig(args.output.with_suffix(suffix),dpi=300,facecolor='white')
    plt.close(fig)
    provenance={'schema':'skydivetolab.resource-construction-figure.v1','inputs_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                'scope':'Public-data-only diagnostic; no raw model text or private pixels. Actual three construction attempts, no agent scores or causal effect estimate.',
                'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    args.output.with_suffix('.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print(json.dumps({'figure':str(args.output.with_suffix('.png')),'public_inputs':len(files)}))


if __name__=='__main__':main()
