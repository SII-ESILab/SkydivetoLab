"""Build the separately labeled, task-aware static-note ablation from reviewed data."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE='codex-session-sol-supplement-20261219-v1'
NOTES='codex-session-static-notes-20261219-v1'


def build():
    inputs=[json.loads((ROOT/'dist/research'/f'{name}.json').read_text()) for name in [BASE,NOTES]]
    if any(not d.get('publication_ready') or d.get('running_attempts') for d in inputs):
        raise ValueError('Both reviewed cohorts must be ready before publication')
    rows=[]
    for task in ['sem-scan','xrd-scan']:
        for condition,data in zip(['goal-only','static-notes'],inputs):
            group=next(g for g in data['groups'] if g['task_id']==task and g['model_requested']=='gpt-5.6-sol')
            rows.append(dict(group,condition=condition,cohort=data['cohort']))
    result={'schema':'skydivetolab.static-note-comparison.v1','rows':rows,
        'baseline_cohort':BASE,'note_cohort':NOTES,'note_attempts':len(inputs[1]['attempts']),
        'note_infrastructure_errors':sum(r['status']=='infrastructure_error' for r in inputs[1]['attempts']),
        'notes_sha256_by_task':json.loads((ROOT/'docs/evaluation'/f'{NOTES}.json').read_text())['guidance_sha256_by_task'],
        'interpretation':'Task-aware exploratory sequential comparison. Notes were authored after baseline outcomes and audits, then frozen before six note-conditioned trials. Same requested Sol, task/interface, CLI protocol and 180s budget; conditions are not randomized. This is not held-out evidence or a ScienceCUA reproduction.'}
    (ROOT/'dist/research/method-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    skydive=json.loads((ROOT/'dist/research/results.json').read_text())
    table_rows=[]
    for task,title in [('eds-point','EDS point'),('sem-prepare','SEM preparation'),('xrd-prepare','XRD preparation')]:
        pair=[next(g for g in skydive['groups'] if g['task_id']==task and g['cohort']=='prospective-20261218' and g['guidance']==condition) for condition in ['goal-only','static-notes']]
        table_rows.append(('Skydive / '+title,[(g['successes'],g['attempts'],g['median_wall_s']) for g in pair]))
    for task,title in [('sem-scan','SEM acquisition'),('xrd-scan','XRD acquisition')]:
        pair=[next(g for g in rows if g['task_id']==task and g['condition']==condition) for condition in ['goal-only','static-notes']]
        table_rows.append(('CLI sol / '+title,[(g['successes'],g['scored_attempts'],g['median_submitted_wall_s']) for g in pair]))
    lines=[]
    for title,pair in table_rows:
        (kg,ng,tg),(kn,nn,tn)=pair
        wall=lambda v:'--' if v is None else f'{v:.2f}'
        lines.append(f'{title} & {kg}/{ng} & {kn}/{nn} & {wall(tg)} & {wall(tn)} '+r'\\')
    table=r'\begin{table}[h!]\centering\small'+'\n'+r'\caption{Exploratory static notes. Goal and notes use the same system within each row; notes were authored after failure inspection. Skydive uses the earlier notes; CLI uses separately frozen acquisition notes v2. EDS point has 90 s; other tasks have 180 s. Times are submitted wall medians (s). CLI model identity is requested.}'+'\n'+r'\begin{tabular}{@{}l c c r r@{}}\toprule'+'\n'+r'System / task & Goal & Notes & Goal time & Notes time\\\midrule'+'\n'+'\n'.join(lines)+'\n'+r'\bottomrule\end{tabular}\end{table}'+'\n'
    (ROOT/'paper/generated').mkdir(parents=True,exist_ok=True)
    (ROOT/'paper/generated/ablation_table.tex').write_text(table)
    return result


if __name__=='__main__':
    d=build();print(json.dumps({'note_attempts':d['note_attempts'],'note_infrastructure_errors':d['note_infrastructure_errors']}))
