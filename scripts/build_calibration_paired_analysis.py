"""Post-hoc paired description of the reviewed calibration study; no model calls."""
import hashlib
import json
from pathlib import Path
import statistics
from build_calibration_comparison import load, ROOT, MODELS, SEEDS


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    (ROOT / 'paper/figures').mkdir(parents=True, exist_ok=True)
    (ROOT / 'dist/media').mkdir(parents=True, exist_ok=True)
    source = ROOT / 'dist/research/calibration-memory-comparison.json'
    comparison = json.loads(source.read_text())
    verified = load()
    if comparison != verified:
        raise ValueError('Merged comparison is stale; regenerate from reviewed cohorts first')
    lookup = {(r['model_requested'], r['scene_seed'], r['condition']): r
              for r in comparison['attempts']}
    rows = []
    for model in MODELS:
        for seed in SEEDS:
            direct, note = [lookup[model, seed, c] for c in ['direct', 'memory']]
            observed = all(r['status'] == 'submitted' and r.get('submitted_wall_s') is not None
                           for r in [direct, note])
            row = {'model_requested': model, 'scene_seed': seed,
                   'direct_attempt_id': direct['attempt_id'], 'note_attempt_id': note['attempt_id'],
                   'direct_outcome': direct['outcome'], 'note_outcome': note['outcome'],
                   'direct_submitted_wall_s': direct.get('submitted_wall_s'),
                   'note_submitted_wall_s': note.get('submitted_wall_s'),
                   'paired_submitted_time_observed': observed,
                   'note_minus_direct_wall_s': round(note['submitted_wall_s'] - direct['submitted_wall_s'], 3) if observed else None,
                   'direct_policy_requests': direct['requests'], 'note_policy_requests': note['requests'],
                   'note_minus_direct_policy_requests': note['requests'] - direct['requests'],
                   'direct_lab_actions': direct.get('simulator_actions'), 'note_lab_actions': note.get('simulator_actions'),
                   'note_updates': note.get('operational_note_updates'),
                   'median_note_chars': note.get('median_operational_note_chars')}
            rows.append(row)
    groups = []
    for model in MODELS:
        selected = [r for r in rows if r['model_requested'] == model]
        differences = [r['note_minus_direct_wall_s'] for r in selected if r['paired_submitted_time_observed']]
        groups.append({'model_requested': model, 'pairs': len(selected), 'observed_time_pairs': len(differences),
                       'note_slower_pairs': sum(x > 0 for x in differences),
                       'note_faster_pairs': sum(x < 0 for x in differences),
                       'equal_time_pairs': sum(x == 0 for x in differences),
                       'median_paired_time_difference_s': statistics.median(differences) if differences else None,
                       'median_paired_request_difference': statistics.median(r['note_minus_direct_policy_requests'] for r in selected)})
    result = {'schema': 'skydivetolab.calibration-paired-description.v1', 'study': comparison['study'],
              'analysis_timing': 'post-hoc descriptive analysis after all outcomes were reviewed',
              'difference_direction': 'explicit note minus direct',
              'comparison_sha256': digest(source), 'master_plan_sha256': comparison['master_plan_sha256'],
              'cohort_sources': comparison['sources'], 'pairs': rows, 'groups': groups,
              'scope': 'Six matched initializations of a known task; deterministic order and three pairs per requested model. Both retain conversation and built-in OLS. No significance test, causal effect, model identity verification, dollar-cost estimate or ranking.'}
    output = ROOT / 'dist/research/calibration-paired-description.json'
    output.write_text(json.dumps(result, indent=2) + '\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'pdf.fonttype': 42,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'text.color': '#253c50', 'axes.labelcolor': '#253c50'})
    fig, axes = plt.subplots(1, 2, figsize=(6.85, 2.85), sharey=True)
    for index, (key, title, unit) in enumerate([
            ('note_minus_direct_wall_s', 'A  Submitted time difference', 'Seconds · note minus direct'),
            ('note_minus_direct_policy_requests', 'B  Policy request difference', 'Requests · note minus direct')]):
        ax = axes[index]
        ax.axvline(0, color='#8195a4', linewidth=.8)
        for y, row in enumerate(rows):
            value = row[key]
            if value is None:
                ax.text(0, y, 'Unobserved', fontsize=6)
                continue
            color = '#2477b6' if row['model_requested'] == MODELS[0] else '#d67e35'
            ax.plot([0, value], [y, y], color=color, linewidth=2, alpha=.5)
            ax.scatter(value, y, color=color, s=28, zorder=3)
            ax.annotate(f'{value:+.1f}' if index == 0 else f'{value:+d}', (value, y),
                        xytext=(5 if value >= 0 else -5, 0), textcoords='offset points',
                        ha='left' if value >= 0 else 'right', va='center', fontsize=7)
        ax.set_title(title, loc='left', fontsize=8.5, weight='bold', pad=12)
        ax.set_xlabel(unit)
        ax.grid(axis='x', alpha=.13)
        ax.set_axisbelow(True)
        ax.margins(x=.30)
    axes[0].set_yticks(range(len(rows)), [('Sol' if r['model_requested'] == MODELS[0] else 'Terra') + ' / ' + str(r['scene_seed']) for r in rows])
    axes[0].invert_yaxis()
    fig.text(.13, .01, 'Post-hoc description; 6 pairs. All 12 pass. Deterministic order; no causal or ranking claim.', fontsize=6, color='#687b89')
    fig.tight_layout(rect=(0, .04, 1, 1), w_pad=2)
    image = ROOT / 'dist/media/calibration-paired-differences.png'
    fig.savefig(image, dpi=220, bbox_inches='tight')
    fig.savefig(ROOT / 'paper/figures/calibration_paired_differences.pdf', bbox_inches='tight')
    plt.close(fig)
    (ROOT / 'dist/media/calibration-paired-differences.json').write_text(json.dumps({
        'schema': 'skydivetolab.figure-provenance.v1', 'analysis_sha256': digest(output),
        'comparison_sha256': digest(source), 'generator_sha256': digest(Path(__file__)),
        'image_sha256': digest(image), 'scope': result['scope']}, indent=2) + '\n')
    print(json.dumps({'analysis': str(output), 'groups': groups}))
    return result


if __name__ == '__main__':
    build()
