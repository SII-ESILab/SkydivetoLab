"""Serve original LabOSBench instrument pages and a shared local trial interface."""
import argparse
import hashlib
import json
import pathlib
import re
import uuid
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit, unquote

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
SOURCE = ROOT / '.local/labosbench/simulator-master'
COMMIT = '1ce7e1bf49f8947d2b91142e573ce6ca653aea63'


def installed():
    stamp = ROOT / '.local/labosbench/installed.json'
    if not stamp.exists():
        return []
    data = json.loads(stamp.read_text())
    return data.get('instruments', []) if data.get('commit') == COMMIT else []


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    def send_bytes(self, data, mime, status=200):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def reply(self, obj, status=200):
        self.send_bytes(json.dumps(obj).encode(), 'application/json; charset=utf-8', status)

    def do_GET(self):
        route = unquote(urlsplit(self.path).path)
        if route == '/api/labos/status':
            return self.reply({'project': 'LabOSBench', 'commit': COMMIT, 'instruments': installed()})
        if route.startswith('/api/labos/records/'):
            name = route.rsplit('/', 1)[-1]
            if not re.fullmatch(r'[a-z0-9-]+-[a-f0-9]{12}\.json', name):
                return self.reply({'error': 'Invalid record name'}, 400)
            file = ROOT / 'evidence/private/instruments' / name
            if not file.is_file():
                return self.reply({'error': 'Record not found'}, 404)
            data = file.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Disposition', 'attachment; filename="' + name + '"')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            return self.wfile.write(data)
        if route.startswith('/static/'):
            file = (SOURCE / route.lstrip('/')).resolve()
            if (SOURCE / 'static').resolve() not in file.parents or not file.is_file():
                return self.reply({'error': 'Upstream asset not installed'}, 404)
            data = file.read_bytes()
            mime = self.guess_type(str(file))
            if file.suffix == '.html':
                text = data.decode('utf-8')
                # Add only trial logging. The original controls and grader stay intact.
                addition = '<script type="module" src="/modules/labos-frame.mjs?rev=20261219a"></script>'
                text = text.replace('</body>', addition + '</body>')
                data = text.encode('utf-8')
                mime = 'text/html; charset=utf-8'
            return self.send_bytes(data, mime)
        if route == '/':
            self.path = '/instruments.html'
        return super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path != '/api/labos/records':
            return self.reply({'error': 'Unknown route'}, 404)
        origin = self.headers.get('Origin')
        if origin and origin != 'http://' + self.headers.get('Host', ''):
            return self.reply({'error': 'Same-origin requests only'}, 403)
        if self.headers.get_content_type() != 'application/json':
            return self.reply({'error': 'JSON required'}, 415)
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 2_000_000:
                raise ValueError('Invalid record size')
            record = json.loads(self.rfile.read(length))
            if record.get('schema') != 'skydive-lab.instrument-run.v1':
                raise ValueError('Unknown record schema')
            tasks = json.loads((DIST / 'instruments.json').read_text())['tasks']
            task = next((t for t in tasks if t['id'] == record.get('task_id')), None)
            if not task or record.get('upstream_commit') != COMMIT:
                raise ValueError('Unknown task or upstream version')
            upstream = record.get('upstream', {})
            checks = upstream.get('subtasks', [])
            if not isinstance(checks, list):
                raise ValueError('Missing upstream subtask results')
            adapter_checks = record.get('adapter_checks', [])
            if task.get('adapter_version') != record.get('adapter_version'):
                raise ValueError('Unexpected adapter version')
            allowed = task.get('adapter_required', [])
            if not isinstance(adapter_checks, list) or any(s.get('subtask_id') not in allowed for s in adapter_checks if isinstance(s, dict)):
                raise ValueError('Unexpected local checks')
            by_id = {s.get('subtask_id'): s for s in checks + adapter_checks if isinstance(s, dict)}
            if any(s not in by_id for s in task['required']):
                raise ValueError('Incomplete upstream subtask results')
            record['evaluation'] = {
                'source': 'LabOSBench frontend checks + declared local output check' if allowed else 'LabOSBench frontend subtask checker',
                'required': task['required'],
                'passed': [s for s in task['required'] if by_id[s].get('success') is True],
                'success': all(by_id[s].get('success') is True for s in task['required']),
                'upstream_scope_success': upstream.get('success') is True,
                'verification': 'Browser-reported checker output; not an independent replay verification'
            }
            name = re.sub('[^a-z0-9-]', '', task['id']) + '-' + uuid.uuid4().hex[:12] + '.json'
            folder = ROOT / 'evidence/private/instruments'
            folder.mkdir(parents=True, exist_ok=True)
            data = (json.dumps(record, indent=2) + '\n').encode()
            (folder / name).write_bytes(data)
            return self.reply({'saved': name, 'download_url': '/api/labos/records/' + name,
                               'sha256': hashlib.sha256(data).hexdigest(), 'record': record})
        except (ValueError, TypeError, KeyError) as error:
            return self.reply({'error': str(error)}, 400)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=8767)
    args = p.parse_args()
    if not installed():
        p.error('Run python3 scripts/setup_labosbench.py first')
    Handler.extensions_map.update({'.mjs': 'text/javascript; charset=utf-8', '.mp4': 'video/mp4'})
    print('LabOSBench workbench: http://127.0.0.1:%d/instruments.html' % args.port, flush=True)
    ThreadingHTTPServer(('127.0.0.1', args.port), Handler).serve_forever()
