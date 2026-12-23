"""Prepare installed instrument frontends for static website hosting.

Generated third-party assets stay out of Git and the portable source ZIP.
Run setup_labosbench.py first to reproduce them from the pinned upstream.
"""
import argparse
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.local/labosbench/simulator-master/static'
DEST = ROOT / 'dist'
FOLDERS = {'sem':'sem', 'xrd':'xrd', 'eds':'eds', 'spm':'spm'}

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--instruments', nargs='+', choices=list(FOLDERS), default=['xrd','eds'])
    p.add_argument('--base-path', default='', help='Static host path prefix, e.g. /SkydivetoLab for GitHub Pages')
    p.add_argument('--output-dir', type=pathlib.Path, default=DEST, help='Website output directory (default: dist)')
    args = p.parse_args()
    destination = args.output_dir.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    base = args.base_path.rstrip('/')
    if not re.fullmatch(r'(?:/[A-Za-z0-9._-]+)*', base) or '..' in base.split('/'):
        p.error('base-path must be a URL path prefix with safe path segments')
    for instrument in args.instruments:
        folder = FOLDERS[instrument] + '_simulator'
        source = SOURCE / 'simulator' / folder
        if not source.is_dir():
            p.error('Install %s first with setup_labosbench.py' % instrument)
        target = destination / 'static/simulator' / folder
        shutil.copytree(source, target, dirs_exist_ok=True)
        for html in target.glob('*.html'):
            text = html.read_text()
            addition = '<script type="module" src="%s/modules/labos-frame.mjs?rev=20261219b"></script>' % base
            if addition not in text:
                html.write_text(text.replace('</body>', addition + '</body>'))
        shutil.copy2(SOURCE / ('benchmark_' + instrument + '.js'), destination / 'static' / ('benchmark_' + instrument + '.js'))
        if instrument == 'sem':
            shutil.copy2(SOURCE / 'sem_single_step_api.js', destination / 'static/sem_single_step_api.js')
        if base:
            # Rebase original absolute asset references for a project Pages site.
            for file in target.rglob('*'):
                if file.is_file() and file.suffix in {'.html','.js','.css','.svg'}:
                    file.write_text(file.read_text().replace('/static/', base + '/static/'))
    runtime = {'schema':'skydive-lab.instrument-runtime.v1',
               'upstream_commit':'1ce7e1bf49f8947d2b91142e573ce6ca653aea63',
               'instruments':args.instruments, 'base_path':base}
    (destination / 'instrument-runtime.json').write_text(json.dumps(runtime, indent=2) + '\n')
    print('Static instrument bundle ready:', ', '.join(args.instruments))
