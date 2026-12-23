"""Synthetic protocol checks only; no credentials, subprocess or model request."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from sciencecua_cli_transport import request_contract,assistant_message,CliFunctionRelay,CodexConstructionSession,TransportError,safe_failure
from eval_model_api import ProviderError

TOOL={'type':'function','function':{'name':'read_evidence','description':'Read a supplied source excerpt',
    'parameters':{'type':'object','properties':{'id':{'type':'string'}},'required':['id']}}}
PAYLOAD={'model':'fixture','messages':[{'role':'system','content':'Use only source evidence'},
    {'role':'user','content':'Explain the reader controls'}],'tools':[TOOL],'parallel_tool_calls':False,'stream':True}
TEXT=json.dumps({'kind':'text','text':'Source-grounded fixture text','name':None,'arguments_json':None})
FUNCTION=json.dumps({'kind':'function_call','text':None,'name':'read_evidence','arguments_json':'{"id":"source-1"}'})


class ConstructionCliChecks(unittest.TestCase):
    def test_contract_retains_single_declared_function_and_rejects_hosted_or_image_access(self):
        schema,names,required=request_contract(PAYLOAD,'fixture')
        self.assertEqual(names,['read_evidence']);self.assertFalse(required)
        self.assertEqual(set(schema['required']),{'kind','text','name','arguments_json'})
        for changed in [{'tools':[{'type':'web_search'}]},{'tools':[None]},
                        {'messages':[{'role':'user','content':[{'type':'image_url','image_url':{'url':'private'}}]}]},
                        {'parallel_tool_calls':True},{'model':'different'}]:
            with self.assertRaises(TransportError):request_contract(dict(PAYLOAD,**changed),'fixture')
        forced=dict(PAYLOAD,tool_choice={'type':'function','function':{'name':'read_evidence'}})
        self.assertTrue(request_contract(forced,'fixture')[2])

    def test_one_function_proposal_returns_to_upstream_without_execution_or_argument_repair(self):
        _,names,required=request_contract(PAYLOAD,'fixture')
        message,finish=assistant_message(FUNCTION,names,required)
        self.assertEqual(finish,'tool_calls');self.assertEqual(len(message['tool_calls']),1)
        self.assertEqual(message['tool_calls'][0]['function']['arguments'],'{"id":"source-1"}')
        for bad in [json.dumps({'kind':'function_call','text':None,'name':'shell','arguments_json':'{}'}),
                    json.dumps({'kind':'function_call','text':None,'name':'read_evidence','arguments_json':'[]'}),
                    json.dumps({'kind':'function_call','text':None,'name':'read_evidence','arguments_json':'{"id":NaN}'}),
                    json.dumps({'kind':'function_call','text':'hidden','name':'read_evidence','arguments_json':'{}'})]:
            with self.assertRaises(TransportError):assistant_message(bad,names,required)
        with self.assertRaises(TransportError):assistant_message(TEXT,names,True)
        _,none,_=request_contract(dict(PAYLOAD,tool_choice='none'),'fixture')
        with self.assertRaises(TransportError):assistant_message(FUNCTION,none,False)

    def test_native_client_sends_text_schema_only_and_retains_null_protocol_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            session=CodexConstructionSession({'trace_root':folder},'fixture');sent=[]
            session._start=lambda instructions,deadline:setattr(session,'thread_id','one-request')
            session._rpc=lambda method,params,deadline:(sent.append((method,params)) or {'turn':{'id':'t'}})
            events=iter([{'method':'item/completed','params':{'item':{'type':'agentMessage','text':FUNCTION}}},
                {'method':'turn/completed','params':{'turn':{'id':'t','status':'completed'}}}])
            session._read=lambda deadline:next(events)
            result=session.infer_payload(PAYLOAD,10)
            self.assertEqual(json.loads(result['text'])['text'],None)
            self.assertEqual(sent[0][1]['input'][0]['type'],'text');self.assertEqual(len(sent[0][1]['input']),1)
            original=json.loads(sent[0][1]['input'][0]['text'])
            self.assertEqual(original['messages'],PAYLOAD['messages']);self.assertEqual(original['tools'],PAYLOAD['tools'])
            self.assertEqual(result['usage'],{})

    def test_native_cli_tool_item_aborts_without_becoming_an_upstream_function(self):
        with tempfile.TemporaryDirectory() as folder:
            session=CodexConstructionSession({'trace_root':folder},'fixture')
            session._start=lambda instructions,deadline:setattr(session,'thread_id','fixture')
            session._rpc=lambda method,params,deadline:{'turn':{'id':'t'}}
            session._read=lambda deadline:{'method':'item/started','params':{'item':{'type':'commandExecution'}}}
            with self.assertRaisesRegex(ProviderError,'disallowed_native_tool'):
                session.infer_payload(PAYLOAD,10)

    def test_http_auth_streaming_accounting_and_missing_usage_stays_missing(self):
        relay=CliFunctionRelay({},'fixture',backend=lambda p,t:{'text':FUNCTION,'usage':{}},fixture=True,max_requests=1)
        base=relay.start()
        def request(token):
            req=urllib.request.Request(base+'/chat/completions',data=json.dumps(PAYLOAD).encode(),
                headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
            return urllib.request.urlopen(req,timeout=3)
        try:
            with self.assertRaises(urllib.error.HTTPError) as error:request('wrong')
            self.assertEqual(error.exception.code,401);self.assertEqual(relay.snapshot()['forwarded_attempts'],0)
            with request(relay.token) as response:
                body=response.read().decode();self.assertEqual(response.headers['Content-Type'],'text/event-stream')
            self.assertIn('tool_calls',body);self.assertIn('[DONE]',body);self.assertNotIn('usage',body)
            row=relay.snapshot()['attempts'][0];self.assertEqual(row['outcome'],'succeeded');self.assertIsNone(row['usage'])
            with self.assertRaises(urllib.error.HTTPError):request(relay.token)
            self.assertEqual(relay.snapshot()['forwarded_attempts'],1)
            self.assertIsNone(relay.snapshot()['max_output_tokens']);self.assertTrue(relay.snapshot()['synthetic_fixture'])
        finally:relay.close()

    def test_failed_or_oversize_output_stops_without_retry_and_does_not_invent_token_caps(self):
        with self.assertRaisesRegex(ValueError,'synthetic'):CliFunctionRelay({},'fixture',backend=lambda p,t:{})
        calls=[]
        def backend(payload,timeout):
            calls.append(payload);return {'text':'x'*2000,'usage':{}}
        relay=CliFunctionRelay({},'fixture',backend=backend,fixture=True,max_return_chars=1024);relay.start()
        try:
            with self.assertRaisesRegex(TransportError,'size_limit'):relay.invoke(PAYLOAD)
            with self.assertRaisesRegex(TransportError,'budget_stopped'):relay.invoke(PAYLOAD)
            self.assertEqual(len(calls),1);self.assertEqual(relay.snapshot()['attempts'][0]['outcome'],'failed')
            self.assertEqual(relay.snapshot()['attempts'][0]['failure']['error_kind'],'generated_return_size_limit')
            self.assertIsNone(relay.snapshot()['generation_output_cap'])
        finally:relay.close()

    def test_failure_diagnostics_never_serialize_arbitrary_error_text_or_types(self):
        secret='SECRET_FIXTURE_DO_NOT_RETAIN'
        for error in [ProviderError(secret), TransportError(secret), KeyError(secret),
                      OSError(2,secret,'/private/'+secret), type(secret,(ValueError,),{})(secret)]:
            diagnostic=safe_failure(error,secret)
            self.assertNotIn(secret,json.dumps(diagnostic))
            self.assertEqual(diagnostic['stage'],'unknown')
        self.assertEqual(safe_failure(ProviderError('request_timeout'),'wait_reply')['error_kind'],'request_timeout')
        self.assertEqual(safe_failure(FileNotFoundError(2,secret),'process_spawn')['os_errno'],2)

    def test_backend_failure_is_recorded_once_without_retry_or_invented_usage(self):
        def fail(payload,timeout):raise ProviderError('request_timeout')
        relay=CliFunctionRelay({},'fixture',backend=fail,fixture=True);relay.start()
        try:
            with self.assertRaises(ProviderError):relay.invoke(PAYLOAD)
            row=relay.snapshot()['attempts'][0]
            self.assertEqual(row['failure'],{'error_class':'ProviderError','error_kind':'request_timeout','stage':'backend'})
            self.assertIsNone(row['usage']);self.assertEqual(row['outcome'],'failed')
            with self.assertRaises(TransportError):relay.invoke(PAYLOAD)
            self.assertEqual(len(relay.snapshot()['attempts']),1)
        finally:relay.close()


if __name__=='__main__':unittest.main()
