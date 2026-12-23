"""Typeset two separately frozen planning studies without pooling outcomes.

Both strict public-data loaders must succeed before any report output is
written. This has no model calls and does not regenerate cohort exports.
"""
import hashlib
import json
from pathlib import Path

from build_serial_planning_comparison import load as load_fixed
from build_serial_flex_comparison import load as load_flex

ROOT=Path(__file__).resolve().parents[1]


def build():
    studies=[('Fixed route, seeds 601--603',load_fixed()),
             ('Variable initialization, seeds 701--703',load_flex())]
    rows=[r'\begin{table}[h!]\centering\small',
          r'\caption{Separate planning studies; no pooled rate. Shared budget: 480 s/100 total requests. Targets retain at least 100$\mu$L (fixed) or 120$\mu$L (variable). Intervals exclude infrastructure unknowns. Wall medians use submissions ($n$); call medians use scored attempts. CLI names are requested identifiers.}',
          r'\begin{tabular}{@{}l l c c r r r c@{}}\toprule',
          r'CLI & Method & Passed & CI (\%) & Wall s ($n$) & All calls & Plan calls & Infra\\\midrule']
    for index,(label,data) in enumerate(studies):
        if not data['complete'] or not data['publication_reviewed'] or data['completed_cells']!=12:
            raise ValueError('Both exact reviewed studies are required')
        if data['budget_s']!=480 or data['max_requests']!=100:
            raise ValueError('Unexpected shared budget')
        if index:rows.append(r'\midrule')
        rows.append(r'\multicolumn{8}{@{}l}{\textit{'+label+r'}}\\')
        for model in ['gpt-5.6-sol','gpt-5.6-terra']:
            for condition in ['direct','plan-act']:
                matches=[g for g in data['groups'] if (g['model_requested'],g['condition'])==(model,condition)]
                if len(matches)!=1 or matches[0]['actual_attempts']!=3:
                    raise ValueError('Incorrect report group coverage')
                g=matches[0];ci='--' if g['wilson95'] is None else '['+', '.join(f'{100*x:.0f}' for x in g['wilson95'])+']'
                wall='--' if g['median_submitted_wall_s'] is None else f"{g['median_submitted_wall_s']:.2f} ({g['submitted_time_n']})"
                number=lambda x:'--' if x is None else f'{x:g}'
                values=[model.split('-')[-1].title(),'Direct' if condition=='direct' else 'Plan + act',
                        f"{g['successes']}/{g['scored']}",ci,wall,number(g['median_policy_calls']),
                        number(g['median_planner_requests']),str(g['infrastructure'])]
                rows.append(' & '.join(values)+r' \\')
    rows.append(r'\bottomrule\end{tabular}\label{tab:planning-joint}\end{table}')
    text='\n'.join(rows)+'\n';destination=ROOT/'paper/generated';destination.mkdir(parents=True,exist_ok=True)
    provenance={'scope':'Two separately frozen studies; no pooling, rescoring or added trials.',
        'studies':[{'study':d['study'],'master_plan_sha256':d['master_plan_sha256'],
                    'sources':d['sources']} for _,d in studies],
        'table_sha256':hashlib.sha256(text.encode()).hexdigest()}
    (destination/'planning_joint_table.tex').write_text(text)
    (destination/'planning_joint_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print(json.dumps({'studies':len(studies),'rows':8,'pooled':False}))


if __name__=='__main__':build()
