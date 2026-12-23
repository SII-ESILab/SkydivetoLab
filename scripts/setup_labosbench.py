"""Download pinned LabOSBench browser assets into ignored local storage."""
import argparse
import concurrent.futures
import hashlib
import json
import pathlib
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMMIT = '1ce7e1bf49f8947d2b91142e573ce6ca653aea63'
FOLDERS = {'sem': 'sem', 'xrd': 'xrd', 'spm': 'spm', 'eds': 'eds',
           'apt': 'apt', 'fib': 'fib', 'lfm': 'lm', 'tem': 'tem'}


def blob_hash(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def install(instruments, workers=8):
    manifest = json.loads((ROOT / 'adapters/labosbench/assets.lock.json').read_text())
    dest = ROOT / '.local/labosbench'
    selected = set(FOLDERS[x] + '_simulator' for x in instruments)
    entries = [x for x in manifest['files'] if '/simulator/' not in x['path']
               or x['path'].split('/')[3] in selected]
    def fetch(entry):
        relative = pathlib.PurePosixPath(entry['path'])
        if '..' in relative.parts or relative.is_absolute():
            raise ValueError('Invalid manifest path')
        target = dest / relative
        if target.exists() and blob_hash(target.read_bytes()) == entry['sha']:
            return
        url = 'https://raw.githubusercontent.com/Su-ISE-2001/LABOSBENCH/' + COMMIT + '/' + entry['path']
        for attempt in range(5):
            try:
                with urllib.request.urlopen(url, timeout=30) as response:
                    data = response.read()
                if blob_hash(data) != entry['sha']:
                    raise ValueError('Upstream asset hash mismatch: ' + entry['path'])
                target.parent.mkdir(parents=True, exist_ok=True)
                temp = target.with_name(target.name + '.part')
                temp.write_bytes(data)
                temp.replace(target)
                return
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(min(attempt + 1, 3))
    print('Checking/downloading %d pinned files for %s' % (len(entries), ', '.join(instruments)), flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for count, _ in enumerate(pool.map(fetch, entries), 1):
            if count % 25 == 0 or count == len(entries):
                print('%d / %d assets ready' % (count, len(entries)), flush=True)
    stamp = dest / 'installed.json'
    prior = json.loads(stamp.read_text()) if stamp.exists() else {'instruments': []}
    ready = sorted(set(prior['instruments']) | set(instruments)) if prior.get('commit') == COMMIT else sorted(instruments)
    stamp.write_text(json.dumps({'commit': COMMIT, 'instruments': ready}, indent=2) + '\n')
    print('Ready. Run: python3 scripts/labosbench_bridge.py', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--instruments', nargs='+', choices=list(FOLDERS), default=['xrd', 'spm', 'eds'])
    parser.add_argument('--workers', type=int, default=8)
    args = parser.parse_args()
    if not 1 <= args.workers <= 16:
        parser.error('--workers must be between 1 and 16')
    install(args.instruments, args.workers)
