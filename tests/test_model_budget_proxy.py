"""Real loopback HTTP integration; no external calls or account credentials."""
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import tempfile
from argparse import Namespace
from unittest.mock import patch
from pathlib import Path
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from model_budget_proxy import ModelBudgetGate


class BudgetProxyChecks(unittest.TestCase):
    def setUp(self):
        self.seen, self.mode = [], 'json'
        self.arrived, self.release = threading.Event(), threading.Event()
        owner = self
        class Provider(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                owner.seen.append({'body':body, 'auth':self.headers.get('Authorization')})
                if owner.mode == 'wait':
                    owner.arrived.set(); owner.release.wait(3)
                if owner.mode in ('401', '429', '302'):
                    self.send_response(int(owner.mode))
                    if owner.mode == '302': self.send_header('Location', '/must-not-follow')
                    self.end_headers(); self.wfile.write(b'private upstream error payload'); return
                usage = {'input_tokens':70, 'output_tokens':11, 'total_tokens':81}
                result = {'status':'completed', 'usage':usage, 'output':[]}
                if owner.mode == 'missing': result.pop('usage')
                if body.get('messages') is not None:
                    result = {'choices':[{'finish_reason':'stop'}],
                              'usage':{'prompt_tokens':70, 'completion_tokens':11, 'total_tokens':81}}
                if owner.mode in ('sse','interrupted'):
                    event = {'type':'response.completed', 'response':result}
                    # Split one SSE event across network writes; retain exact wire bytes.
                    encoded = ('event: response.completed\r\ndata: '+json.dumps(event)+'\r\n\r\n').encode()
                    if owner.mode == 'interrupted': encoded=b'data: {"type":"response.created"}\n\n'
                    self.send_response(200); self.send_header('Content-Type','text/event-stream')
                else:
                    encoded = json.dumps(result).encode()
                    self.send_response(200); self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(encoded))); self.end_headers()
                self.wfile.write(encoded[:20]); self.wfile.flush(); self.wfile.write(encoded[20:])
        self.server = ThreadingHTTPServer(('127.0.0.1',0), Provider)
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
        self.gates = []

    def tearDown(self):
        self.release.set()
        for gate in self.gates: gate.close()
        self.server.shutdown(); self.server.server_close(); self.thread.join()

    def gate(self, **kwargs):
        protocol=kwargs.pop('protocol','responses')
        gate=ModelBudgetGate({'base_url':'http://127.0.0.1:'+str(self.server.server_port)+'/v1',
                              'api_key':'provider-test-credential','protocol':protocol},
                             'test-model',max_output_tokens=128,timeout=3,**kwargs)
        url=gate.start(); self.gates.append(gate)
        return gate,url

    def call(self, gate, url, payload=None, token=None, route='/responses'):
        data=json.dumps(payload or {'model':'test-model','input':'non-sensitive test'}).encode()
        request=urllib.request.Request(url+route,data=data,headers={
            'Content-Type':'application/json','Authorization':'Bearer '+(token or gate.token)})
        try:
            with urllib.request.urlopen(request,timeout=4) as response:
                return response.status,response.read()
        except urllib.error.HTTPError as error:
            with error: return error.code,error.read()

    def test_output_cap_and_credential_isolation(self):
        gate,url=self.gate()
        status,_=self.call(gate,url,{'model':'test-model','input':'task','max_output_tokens':9999})
        self.assertEqual(status,200)
        self.assertEqual(self.seen[0]['body']['max_output_tokens'],128)
        self.assertEqual(self.seen[0]['auth'],'Bearer provider-test-credential')
        snapshot=json.dumps(gate.snapshot())
        self.assertNotIn(gate.token,snapshot); self.assertNotIn('provider-test-credential',snapshot)
        self.assertNotIn('non-sensitive test',snapshot)
        self.assertEqual(gate.snapshot()['attempts'][0]['usage']['output_tokens'],11)

    def test_concurrent_requests_cannot_exceed_global_cap(self):
        gate,url=self.gate(max_requests=1); self.mode='wait'
        with ThreadPoolExecutor(max_workers=8) as pool:
            first=pool.submit(self.call,gate,url)
            self.assertTrue(self.arrived.wait(2))
            rest=list(pool.map(lambda _:self.call(gate,url),range(7)))
            self.release.set(); self.assertEqual(first.result()[0],200)
        self.assertTrue(all(code==409 for code,_ in rest))
        self.assertEqual(self.call(gate,url)[0],429)
        self.assertEqual(len(self.seen),1)
        self.assertEqual(gate.snapshot()['forwarded_attempts'],1)

    def test_retries_cannot_exceed_forwarded_attempt_cap(self):
        gate,url=self.gate(max_requests=2)
        self.assertEqual([self.call(gate,url)[0] for _ in range(6)],[200,200,429,429,429,429])
        self.assertEqual(len(self.seen),2)

    def test_provider_errors_stop_later_retries_without_body_or_redirect(self):
        for mode in ('401','429','302'):
            gate,url=self.gate(); self.mode=mode
            status,body=self.call(gate,url)
            self.assertEqual(status,502); self.assertNotIn(b'private upstream',body)
            self.assertEqual(self.call(gate,url)[0],429)
            self.assertEqual(gate.snapshot()['forwarded_attempts'],1)
            self.assertEqual(gate.snapshot()['stop_reason'],'provider_http_'+mode)
        self.assertEqual(len(self.seen),3)

    def test_missing_usage_is_unknown_and_stops_next_request(self):
        gate,url=self.gate(); self.mode='missing'; self.call(gate,url)
        self.assertEqual(self.call(gate,url)[0],429)
        row=gate.snapshot()['attempts'][0]
        self.assertIsNone(row['usage'])
        self.assertEqual(row['outcome'],'usage_missing_or_partial')

    def test_streaming_terminal_and_usage_are_observed_without_rewriting(self):
        gate,url=self.gate(); self.mode='sse'
        status,body=self.call(gate,url,{'model':'test-model','input':'task','stream':True})
        self.assertEqual(status,200); self.assertIn(b'event: response.completed\r\n',body)
        row=gate.snapshot()['attempts'][0]
        self.assertEqual(row['terminal'],'response.completed')
        self.assertEqual(row['usage']['total_tokens'],81)
        self.assertEqual(row['outcome'],'completed')

    def test_interrupted_stream_cannot_be_counted_completed(self):
        gate,url=self.gate(); self.mode='interrupted'
        self.call(gate,url,{'model':'test-model','input':'task','stream':True})
        self.assertEqual(self.call(gate,url)[0],429)
        self.assertEqual(gate.snapshot()['stop_reason'],'interrupted_response')

    def test_disallowed_requests_never_reach_provider(self):
        gate,url=self.gate(max_input_bytes=1024)
        for payload in [{'model':'wrong'}, {'model':'test-model','previous_response_id':'server-context'},
                        {'model':'test-model','tools':[{'type':'web_search'}]},
                        {'model':'test-model','max_output_tokens':False},
                        {'model':'test-model','input':'x'*1100}]:
            self.assertIn(self.call(gate,url,payload)[0],(400,413))
        self.assertEqual(self.call(gate,url,token='wrong')[0],401)
        self.assertEqual(self.call(gate,url,route='/responses/input_tokens')[0],404)
        self.assertEqual(self.seen,[])

    def test_chat_cap_and_usage_normalization(self):
        gate,url=self.gate(protocol='chat_completions')
        status,_=self.call(gate,url,{'model':'test-model','messages':[], 'max_tokens':64},route='/chat/completions')
        self.assertEqual(status,200)
        self.assertNotIn('max_tokens',self.seen[0]['body'])
        self.assertEqual(self.seen[0]['body']['max_completion_tokens'],64)
        self.assertEqual(gate.snapshot()['attempts'][0]['usage']['input_tokens'],70)

    def test_launcher_isolates_credentials_and_records_a_successful_local_request(self):
        import run_sciencecua_construction as launcher
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); app=root/'app'; app.mkdir(); (app/'__init__.py').touch()
            # A toy child exercises wrapper transport and environment handling.
            # It does not stand in for ScienceCUA's scientific method.
            (app/'cli.py').write_text("""
import argparse,json,os,urllib.request
p=argparse.ArgumentParser();p.add_argument('--api-base-url');p.add_argument('--api-model')
a,_=p.parse_known_args()
assert 'UNRELATED_API_KEY' not in os.environ
key=os.environ['SCIENCECUA_MODEL_API_KEY']
assert key!='provider-test-credential'
request=urllib.request.Request(a.api_base_url+'/responses',
 data=json.dumps({'model':a.api_model,'input':'toy construction test'}).encode(),
 headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
with urllib.request.urlopen(request,timeout=3) as response: assert response.status==200
""")
            resource=root/'resource.html'; resource.write_text('<p>Public test resource.</p>')
            args=Namespace(checkout=root,python=Path(sys.executable),input=resource,
                software='test',version='test',model='test-model',provider='loopback-fake',
                reasoning_effort='low',max_wall=5,max_requests=2,max_input_bytes=131072,
                max_output_tokens=128,candidates=2)
            provider={'base_url':'http://127.0.0.1:'+str(self.server.server_port)+'/v1',
                      'api_key':'provider-test-credential','protocol':'responses'}
            with patch.object(launcher,'ROOT',root),patch.dict(os.environ,{'UNRELATED_API_KEY':'test-inherited-token'}):
                result=launcher.run_construction(args,provider)
            manifest=json.loads((Path(result['path'])/'manifest.json').read_text())
            self.assertEqual(result['status'],'completed')
            self.assertEqual(manifest['transport_budget']['forwarded_attempts'],1)
            self.assertEqual(manifest['transport_budget']['attempts'][0]['outcome'],'completed')
            self.assertEqual(len(self.seen),1)


if __name__=='__main__': unittest.main()
