"""Compact report figure/table from complete reviewed serial and calibration data."""
import hashlib
import json
from pathlib import Path
from build_calibration_comparison import ROOT, MODELS, SEEDS, load


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    (ROOT / 'paper/figures').mkdir(parents=True, exist_ok=True)
    (ROOT / 'paper/generated').mkdir(parents=True, exist_ok=True)
    serial_path = ROOT / 'dist/research/browser-serial-cli-20261219-v2.json'
    serial = json.loads(serial_path.read_text())
    calibration = load()
    cells = {(r['model_requested'], r['scene_seed']): r for r in serial['attempts']}
    expected = {(m, s) for m in MODELS for s in [401, 402, 403]}
    if not serial.get('complete') or not serial.get('publication_reviewed') or serial.get('running_attempts') or set(cells) != expected or len(serial['attempts']) != 6:
        raise ValueError('Serial summary requires exactly six finalized, reviewed cells')
    if len(calibration['attempts']) != 12:
        raise ValueError('Calibration summary requires twelve reviewed cells')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'pdf.fonttype': 42,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'text.color': '#253c50', 'axes.labelcolor': '#253c50'})
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.85, 2.5), gridspec_kw={'width_ratios': [1.2, 1]})
    order = [(m, s) for s in [401, 402, 403] for m in MODELS]
    for y, (model, seed) in enumerate(order):
        row = cells[model, seed]
        p = row.get('serial_procedure')
        unknown = row['status'] == 'infrastructure_error'
        values = [p['endpoint_wells'] if p else None, p['fresh_measurement_wells'] if p else None,
                  int(p['route_passed']) if p else None, None if unknown else int(row['outcome'])]
        for x, (value, total) in enumerate(zip(values, [3, 3, 1, 1])):
            color = '#f0f3f5' if value is None else '#dceee9' if value == total else '#f7e4d6'
            text = ('?' if unknown else '–') if value is None else f'{value}/{total}' if total == 3 else 'Pass' if value else 'Fail'
            a.add_patch(FancyBboxPatch((x-.43, y-.34), .86, .68, boxstyle='round,pad=0.02,rounding_size=0.05', facecolor=color, edgecolor='white'))
            a.text(x, y, text, ha='center', va='center', fontsize=7)
    a.set(xlim=(-.55, 3.5), ylim=(5.6, -.6), xticks=range(4), xticklabels=['Targets', 'Fresh', 'Route', 'Finish'],
          yticks=range(6), yticklabels=[('Sol' if m == MODELS[0] else 'Terra')+' / '+str(s) for m, s in order])
    a.tick_params(length=0, labelsize=7)
    a.xaxis.tick_top()
    for spine in a.spines.values():
        spine.set_visible(False)
    a.set_title('A  Serial v2 · 360 s / 80 calls', loc='left', fontsize=8.5, weight='bold', y=1.19)
    a.text(0, -.14, 'Targets/fresh: wells; route/finish: runs. ? unknown.', transform=a.transAxes, fontsize=6, color='#687b89')
    b.axhspan(-3, 3, color='#e8f1e8', alpha=.8)
    b.axhline(0, color='#aab8c4', linewidth=.8)
    for index, (model, condition) in enumerate((m, c) for m in MODELS for c in ['direct', 'memory']):
        rows = [r for r in calibration['attempts'] if r['model_requested'] == model and r['condition'] == condition and r.get('quantitative_result')]
        x = [SEEDS.index(r['scene_seed']) + [-.21, -.07, .07, .21][index] for r in rows]
        y = [100*(r['quantitative_result']['submitted_um']/r['quantitative_result']['actual_um']-1) for r in rows]
        b.scatter(x, y, s=27, marker='o' if condition == 'direct' else 'D', edgecolor='white', linewidth=.5,
                  color='#2477b6' if model == MODELS[0] else '#d67e35',
                  label=('Sol' if model == MODELS[0] else 'Terra')+'/'+('direct' if condition == 'direct' else 'note'), zorder=3)
    b.set(xticks=range(3), xticklabels=SEEDS, xlabel='Calibration initialization seed',
          ylim=(-3.7, 3.7), xlim=(-.5, 2.5), ylabel='Signed concentration error (%)')
    b.set_title('B  Calibration · 480 s / 100 calls', loc='left', fontsize=8.5, weight='bold', y=1.19)
    b.legend(loc='lower left', ncol=2, frameon=False, fontsize=6, handletextpad=.3, columnspacing=.7)
    b.grid(alpha=.13)
    b.set_axisbelow(True)
    fig.tight_layout(rect=(0, .03, 1, 1), w_pad=2)
    figure = ROOT / 'paper/figures/scientific_summary.pdf'
    fig.savefig(figure, bbox_inches='tight')
    plt.close(fig)
    lines = []
    for group in serial['groups'] + calibration['groups']:
        task = 'Serial v2' if group.get('task_id') == 'serial' else 'Calibration'
        method = 'Direct' if group.get('condition', 'direct') == 'direct' else 'Note'
        model = 'Sol' if group['model_requested'] == MODELS[0] else 'Terra'
        ci = '[%d, %d]' % tuple(round(100*x) for x in group['wilson95']) if group['wilson95'] else '--'
        wall = '--' if group['median_submitted_wall_s'] is None else f"{group['median_submitted_wall_s']:.2f} ({group['submitted_time_n']})"
        lines.append(f"{task} & {model} & {method} & {group['successes']}/{group['scored']} & {ci} & {wall} & {group['median_policy_calls']:g} & {group['infrastructure']} "+r'\\')
    table = r'''\begin{table}[h!]\centering\small
\caption{Separate frozen task revisions and budgets. Wilson 95\% intervals exclude infrastructure outcomes. Wall medians use submitted runs ($n$); call medians use scored attempts, including unsubmitted failures. CLI identifiers are requested.}
\begin{tabular}{@{}l l l c c r r c@{}}\toprule
Task & CLI & Method & Passed & CI (\%) & Wall s ($n$) & Calls & Infra\\\midrule
'''+'\n'.join(lines)+'\n'+r'\bottomrule\end{tabular}\label{tab:scientific-summary}\end{table}'+'\n'
    (ROOT / 'paper/generated/scientific_summary_table.tex').write_text(table)
    (ROOT / 'paper/generated/scientific_summary_provenance.json').write_text(json.dumps({
        'serial_source_sha256': sha(serial_path), 'calibration_source_sha256': sha(ROOT / 'dist/research/calibration-memory-comparison.json'),
        'generator_sha256': sha(Path(__file__)), 'figure_sha256': sha(figure),
        'scope': 'Editorial condensation only; no new attempts, altered outcomes or pooled budgets.'}, indent=2)+'\n')
    print(figure)


if __name__ == '__main__':
    build()
