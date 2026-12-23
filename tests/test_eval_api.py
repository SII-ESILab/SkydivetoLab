"""Protocol, credential-boundary and action validation checks (no paid API calls)."""
import json
from pathlib import Path
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from eval_model_api import ProviderError, infer, parse_action, request_json
from run_api_trial import execute, check_instrument_service, ROOT


class ProtocolChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.requests = []
        owner = cls
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                if self.path == '/redirect':
                    self.send_response(302)
                    self.send_header('Location', '/must-not-receive-key')
                    self.end_headers()
                else:
                    self.send_response(401); self.end_headers()
                    self.wfile.write(b'sensitive provider error text')
            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                owner.requests.append((self.path, payload))
                text = '{"action":"click","x":42,"y":31}'
                data = ({'output':[{'type':'message','content':[{'type':'output_text','text':text}]}],
                         'model':'returned-model','usage':{'input_tokens':100}} if self.path == '/responses'
                        else {'choices':[{'message':{'content':text}}], 'model':'returned-model',
                              'usage':{'prompt_tokens':100}})
                encoded = json.dumps(data).encode()
                self.send_response(200); self.send_header('Content-Length',str(len(encoded))); self.end_headers()
                self.wfile.write(encoded)
        cls.server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True); cls.thread.start()
        cls.provider = {'base_url':f'http://127.0.0.1:{cls.server.server_port}', 'api_key':'test-only'}

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()

    def test_both_protocols_send_image_and_keep_model_identity(self):
        for protocol in ['responses','chat_completions']:
            result = infer({**self.provider,'protocol':protocol},'requested-model','rules','task',
                           'data:image/png;base64,TEST')
            self.assertEqual(result['model_returned'],'returned-model')
            self.assertEqual(parse_action(result['text'])['x'],42)
            payload = self.requests[-1][1]
            self.assertEqual(payload['model'],'requested-model')
            self.assertIn('data:image/png;base64,TEST',json.dumps(payload))

    def test_auth_failure_does_not_include_provider_body(self):
        with self.assertRaises(ProviderError) as raised: request_json(self.provider,'failure')
        self.assertEqual(raised.exception.status,401)
        self.assertNotIn('sensitive',str(raised.exception))

    def test_redirect_is_rejected(self):
        with self.assertRaises(ProviderError) as raised: request_json(self.provider,'redirect')
        self.assertEqual(raised.exception.status,302)

    def test_bad_actions_cannot_reach_input_driver(self):
        for action in [{'action':'click','x':-1,'y':2}, {'action':'key','key':'ctrl+l'},
                       {'action':'scroll','x':3,'y':4,'steps':100,'direction':'down'},
                       {'action':'wait','seconds':float('nan')},
                       {'action':'drag','x':3,'y':4,'to_x':1280,'to_y':5}]:
            with patch('run_api_trial.subprocess.run') as driver:
                with self.assertRaises(ValueError): execute(action,'xdotool',{})
                driver.assert_not_called()

    def test_instrument_preflight_rejects_unavailable_or_wrong_local_service(self):
        task=json.loads((ROOT/'dist/instruments.json').read_text())['tasks'][0]
        for fetch in [lambda route: b'Connection refused',
                      lambda route: json.dumps({'project':'Other','commit':'wrong','instruments':['xrd']}).encode()]:
            with self.assertRaisesRegex(ProviderError,'instrument_service_unavailable'):
                check_instrument_service(9180,task,fetch)
        with patch('run_api_trial.urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect=OSError('private network error text')
            with self.assertRaisesRegex(ProviderError,'instrument_service_unavailable') as raised:
                check_instrument_service(9180,task)
            self.assertNotIn('private',str(raised.exception))

    def test_instrument_preflight_requires_exact_frontend_and_original_page(self):
        catalog=json.loads((ROOT/'dist/instruments.json').read_text());task=catalog['tasks'][0]
        paths={'/api/labos/status':json.dumps({'project':'LabOSBench','commit':catalog['upstream_commit'],'instruments':['xrd']}).encode(),
               '/instruments.json':(ROOT/'dist/instruments.json').read_bytes(),
               '/instruments.html':(ROOT/'dist/instruments.html').read_bytes(),
               '/modules/instruments.mjs':(ROOT/'dist/modules/instruments.mjs').read_bytes(),
               '/static/simulator/'+task['path']:b'<html><script src="/modules/labos-frame.mjs"></script></html>'}
        self.assertEqual(check_instrument_service(9180,task,paths.__getitem__)['status'],'ready')
        for route in list(paths)[1:]:
            changed={**paths,route:b'<html>Connection error or stale asset</html>'}
            with self.assertRaises(ProviderError):check_instrument_service(9180,task,changed.__getitem__)

    def test_drag_releases_button_when_motion_fails(self):
        import subprocess
        calls=[]
        def driver(args,**kwargs):
            calls.append(args)
            if len(calls)==3:raise subprocess.CalledProcessError(1,args)
        with patch('run_api_trial.subprocess.run',side_effect=driver), patch('run_api_trial.time.sleep'):
            with self.assertRaises(subprocess.CalledProcessError):
                execute({'action':'drag','x':2,'y':3,'to_x':100,'to_y':50},'xdotool',{})
        self.assertEqual(calls[-1],['xdotool','mouseup','1'])


if __name__ == '__main__': unittest.main()
