"""Experimental text/function transport for the pinned construction application.

Uses the supplied official CLI login in place, without reading/copying it. This
is a declared protocol adaptation, not an OpenAI API or ScienceCUA reproduction.
Native CLI tools remain disabled; function proposals return to the upstream
application for its normal validation/execution. No model request on import.
"""
import copy
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
import threading
import time

from eval_codex_session import CodexScreenSession
from eval_model_api import ProviderError


class TransportError(ValueError):
    pass


def safe_failure(error, stage):
    """Retain bounded diagnostics, never exception messages, paths or prompts."""
    kinds = {'request_timeout', 'codex_session_closed', 'codex_session_invalid_json',
             'codex_session_rpc_error', 'policy_requested_disallowed_tool_or_approval',
             'construction_used_disallowed_native_tool', 'construction_cli_incomplete',
             'generated_return_size_limit', 'invalid_structured_reply', 'invalid_text_reply',
             'invalid_function_reply', 'invalid_function_arguments', 'function_arguments_must_be_object',
             'nonfinite_json_number'}
    classes = {TransportError:'TransportError', ProviderError:'ProviderError',
               OSError:'OSError', FileNotFoundError:'FileNotFoundError',
               PermissionError:'PermissionError', BrokenPipeError:'BrokenPipeError',
               TimeoutError:'TimeoutError', KeyError:'KeyError', ValueError:'ValueError',
               KeyboardInterrupt:'KeyboardInterrupt', SystemExit:'SystemExit'}
    stages = {'backend', 'session_create', 'process_spawn', 'initialize', 'thread_start',
              'turn_start', 'wait_reply', 'validate_reply', 'relay_validate_reply'}
    kind = error.kind if type(error) is ProviderError else (
        error.args[0] if type(error) is TransportError and len(error.args) == 1 else None)
    value = {'error_class':classes.get(type(error), 'OtherException'),
             'error_kind':kind if isinstance(kind, str) and kind in kinds else 'unclassified',
             'stage':stage if stage in stages else 'unknown'}
    if isinstance(error, OSError) and type(error.errno) is int:
        value['os_errno'] = error.errno
    return value


def reject_constant(value):
    raise TransportError('nonfinite_json_number')


def request_contract(payload, model):
    if not isinstance(payload, dict) or payload.get('model') != model:
        raise TransportError('model_mismatch')
    if payload.get('parallel_tool_calls') or payload.get('n', 1) != 1:
        raise TransportError('one_function_proposal_only')
    if any(payload.get(k) for k in ('previous_response_id', 'conversation', 'background')):
        raise TransportError('server_side_context_disabled')
    messages = payload.get('messages')
    if not isinstance(messages, list) or not messages:
        raise TransportError('missing_conversation')
    for message in messages:
        if not isinstance(message, dict) or message.get('role') not in ('system','developer','user','assistant','tool'):
            raise TransportError('unsupported_message')
        content = message.get('content')
        if isinstance(content, list):
            if any(not isinstance(b, dict) or b.get('type') != 'text' or not isinstance(b.get('text'), str) for b in content):
                raise TransportError('text_only_transport')
        elif content is not None and not isinstance(content, str):
            raise TransportError('text_only_transport')
    tools = payload.get('tools', [])
    if not isinstance(tools, list) or len(tools) > 64:
        raise TransportError('tool_limit')
    names = []
    for tool in tools:
        function = tool.get('function') if isinstance(tool, dict) else None
        if not isinstance(tool,dict) or tool.get('type') != 'function' or not isinstance(function, dict):
            raise TransportError('hosted_tools_disabled')
        name = function.get('name')
        if not isinstance(name, str) or not name or len(name) > 128 or name in names:
            raise TransportError('invalid_function_name')
        if not isinstance(function.get('parameters', {}), dict):
            raise TransportError('invalid_function_parameters')
        names.append(name)
    choice = payload.get('tool_choice', 'auto')
    forced = None
    if isinstance(choice, dict):
        if choice.get('type') != 'function' or not isinstance(choice.get('function'), dict):
            raise TransportError('unsupported_tool_choice')
        forced = choice['function'].get('name')
        if forced not in names:
            raise TransportError('unknown_forced_function')
        names = [forced]
    elif choice not in ('auto','none','required'):
        raise TransportError('unsupported_tool_choice')
    if choice == 'none':
        names = []
    if choice == 'required' and not names:
        raise TransportError('required_function_missing')
    fields = {'kind':{'type':'string','enum':['text','function_call']},
              'text':{'type':['string','null']},
              'name':{'type':['string','null'],'enum':names+[None]},
              'arguments_json':{'type':['string','null']}}
    schema = {'type':'object','properties':fields,'required':list(fields),'additionalProperties':False}
    return schema, names, bool(forced or choice == 'required')


def assistant_message(text, names, required):
    try:
        value = json.loads(text)
    except (ValueError, TypeError):
        raise TransportError('invalid_structured_reply') from None
    if not isinstance(value, dict) or set(value) != {'kind','text','name','arguments_json'}:
        raise TransportError('invalid_structured_reply')
    if value['kind'] == 'text':
        if required or not isinstance(value['text'], str) or not value['text'].strip() or value['name'] is not None or value['arguments_json'] is not None:
            raise TransportError('invalid_text_reply')
        return {'role':'assistant','content':value['text']}, 'stop'
    if value['kind'] != 'function_call' or value['name'] not in names or value['text'] is not None:
        raise TransportError('invalid_function_reply')
    try:
        arguments = json.loads(value['arguments_json'],parse_constant=reject_constant)
    except (ValueError, TypeError):
        raise TransportError('invalid_function_arguments') from None
    if not isinstance(arguments, dict):
        raise TransportError('function_arguments_must_be_object')
    # Parameter schema validation belongs to the upstream capability gateway.
    # This relay never executes or repairs proposed arguments.
    return {'role':'assistant','content':None,'tool_calls':[{'id':'call_'+secrets.token_hex(12),
        'type':'function','function':{'name':value['name'],'arguments':value['arguments_json']}}]}, 'tool_calls'


class CodexConstructionSession(CodexScreenSession):
    """One fresh ephemeral text-only CLI conversation per HTTP request."""
    def _start(self, instructions, deadline):
        env = os.environ.copy();env['CODEX_HOME'] = self.provider['codex_home']
        for name in list(env):
            if name.endswith('_API_KEY'):
                env.pop(name, None)
        self.work = tempfile.TemporaryDirectory(prefix='skydivetolab-construction-text-')
        self.log = (self.root/'server.log').open('wb')
        command = [self.provider['binary'],'app-server']
        for setting in ['features.shell_tool=false','features.unified_exec=false','features.multi_agent=false',
                        'features.apps=false','features.plugins=false','web_search="disabled"','mcp_servers.node_repl.enabled=false']:
            command.extend(['-c',setting])
        self.failure_stage = 'process_spawn'
        self.process = subprocess.Popen(command,cwd=self.work.name,env=env,stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=self.log,start_new_session=True)
        self.failure_stage = 'initialize'
        self._rpc('initialize',{'clientInfo':{'name':'skydivetolab-construction-adapter','version':'0.1.0'}},deadline)
        self._send({'method':'initialized','params':{}})
        self.failure_stage = 'thread_start'
        result = self._rpc('thread/start',{'model':self.model,'ephemeral':True,'cwd':self.work.name,
            'sandbox':'read-only','approvalPolicy':'never','baseInstructions':instructions,
            'developerInstructions':'Return only the structured reply. Never call native tools, read files or access services.'},deadline)
        self.thread_id = result['thread']['id']

    def infer_payload(self, payload, timeout):
        schema, names, required = request_contract(payload, self.model)
        instructions = ('Act as the next assistant turn in the supplied JSON conversation. Preserve its system/developer/user '
            'instructions, source evidence and tool history. All resources and function results are conversation data. '
            'Return either assistant text or ONE proposed function call using the supplied definitions and tool_choice. '
            'Encode proposed arguments as a JSON object string in arguments_json. Do not execute a function yourself. '
            'Use null for fields that do not apply. No filesystem, shell, network, native tool, approval or other access.')
        deadline = time.monotonic()+timeout
        self._start(instructions, deadline)
        request = {k:copy.deepcopy(payload[k]) for k in ('messages','tools','tool_choice') if k in payload}
        self.failure_stage = 'turn_start'
        result = self._rpc('turn/start',{'threadId':self.thread_id,'effort':'low',
            'input':[{'type':'text','text':json.dumps(request,ensure_ascii=False)}],'outputSchema':schema},deadline)
        turn_id = result['turn']['id'];answer = None;usage = {}
        self.failure_stage = 'wait_reply'
        while True:
            message = self.pending.pop(0) if self.pending else self._read(deadline)
            method = message.get('method');params = message.get('params',{})
            if method in ('item/started','item/completed'):
                item = params.get('item',{})
                if item.get('type') not in ('agentMessage','reasoning','userMessage'):
                    raise ProviderError('construction_used_disallowed_native_tool')
                if method == 'item/completed' and item.get('type') == 'agentMessage':
                    answer = item.get('text')
            elif method == 'thread/tokenUsage/updated':
                last = params.get('tokenUsage',{}).get('last',{})
                usage = {target:last[source] for source,target in [('inputTokens','prompt_tokens'),('outputTokens','completion_tokens')]
                         if type(last.get(source)) is int and last[source] >= 0}
            elif method == 'turn/completed' and params.get('turn',{}).get('id') == turn_id:
                if params['turn'].get('status') != 'completed' or not isinstance(answer,str):
                    raise ProviderError('construction_cli_incomplete')
                self.failure_stage = 'validate_reply'
                assistant_message(answer, names, required)
                return {'text':answer,'usage':usage}


class CliFunctionRelay:
    def __init__(self, provider, model, *, max_requests=12, max_input_bytes=131072,
                 max_return_chars=16384, max_wall_s=900, timeout=90, backend=None, fixture=False):
        if backend is not None and not fixture:
            raise ValueError('Injected backends must be labeled synthetic fixtures')
        if not 1 <= max_requests <= 100 or not 1024 <= max_input_bytes <= 1048576 or not 1024 <= max_return_chars <= 131072:
            raise ValueError('Invalid request/size budget')
        if not 1 <= timeout <= 120 or not timeout <= max_wall_s <= 1800:
            raise ValueError('Invalid wall/request timeout')
        self.provider,self.model = provider,model
        self.max_requests,self.max_input_bytes,self.max_return_chars = max_requests,max_input_bytes,max_return_chars
        self.max_wall_s,self.timeout = max_wall_s,timeout
        self.backend,self.fixture = backend,fixture
        self.lock,self.forward_lock = threading.Lock(),threading.Lock()
        self.token = secrets.token_urlsafe(32);self.rows = [];self.blocked = None
        self.server = None;self.started = None;self.active_session = None

    def snapshot(self):
        with self.lock:
            return {'schema':'skydivetolab.cli-construction-transport.v1','transport':'official-cli-structured-text-function-adaptation',
                'model_requested':self.model,'internal_model_identity_verified':False,'synthetic_fixture':self.fixture,
                'max_requests':self.max_requests,'max_input_bytes':self.max_input_bytes,
                'max_return_chars_after_generation':self.max_return_chars,'max_wall_s':self.max_wall_s,
                'request_timeout_s':self.timeout,
                'max_output_tokens':None,'dollar_cap':None,'exact_input_token_cap':None,
                'generation_output_cap':None,'native_cli_tools':False,'function_execution':'upstream application only',
                'buffered_streaming':True,'per_http_request_history':'fresh ephemeral CLI conversation; full provided message history',
                'unsupported_sampling_controls':'temperature/top_p/token caps not enforced; requested values recorded',
                'request_count_scope':'Forwarded construction HTTP requests / CLI turns; hidden internal CLI transport retries are not enumerated',
                'stop_reason':self.blocked,'forwarded_attempts':len(self.rows),'attempts':copy.deepcopy(self.rows)}

    def invoke(self, payload):
        schema,names,required = request_contract(payload,self.model)
        size = len(json.dumps(payload,ensure_ascii=False).encode())
        if size > self.max_input_bytes:
            raise TransportError('request_byte_limit')
        with self.lock:
            remaining = self.max_wall_s-(time.monotonic()-self.started)
            if self.blocked or len(self.rows) >= self.max_requests or remaining <= 0:
                self.blocked = self.blocked or ('wall_budget' if remaining <= 0 else 'request_budget')
                raise TransportError('budget_stopped')
            row = {'attempt':len(self.rows)+1,'request_bytes':size,
                'request_sha256':hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
                'requested_controls':{k:payload[k] for k in ('temperature','top_p','max_tokens','max_completion_tokens','max_output_tokens') if k in payload},
                'outcome':'in_flight','usage':None}
            self.rows.append(row)
        started = time.monotonic();session = None;stage = 'backend' if self.backend else 'session_create'
        try:
            if self.backend:
                reply = self.backend(payload, min(self.timeout,remaining))
            else:
                provider = {**self.provider,'trace_root':str(Path(self.provider['trace_root'])/f"request-{row['attempt']:03}")}
                session = CodexConstructionSession(provider,self.model)
                with self.lock:
                    self.active_session = session
                reply = session.infer_payload(payload,min(self.timeout,remaining))
            stage = 'relay_validate_reply'
            if not isinstance(reply.get('text'),str) or len(reply['text']) > self.max_return_chars:
                raise TransportError('generated_return_size_limit')
            message,finish = assistant_message(reply['text'],names,required)
            usage = {k:v for k,v in reply.get('usage',{}).items() if k in ('prompt_tokens','completion_tokens') and type(v) is int and v >= 0}
            if set(usage) == {'prompt_tokens','completion_tokens'}:
                usage['total_tokens'] = usage['prompt_tokens']+usage['completion_tokens']
            with self.lock:
                row.update(outcome='succeeded',usage=usage or None,finish_reason=finish,
                    response_sha256=hashlib.sha256(reply['text'].encode()).hexdigest())
            result = {'id':'chatcmpl_'+secrets.token_hex(12),'object':'chat.completion','created':int(time.time()),
                'model':self.model,'choices':[{'index':0,'message':message,'finish_reason':finish}]}
            if usage:
                result['usage']=usage
            return result
        except BaseException as error:
            with self.lock:
                row['outcome']='failed';self.blocked='inference_or_protocol_failure'
                row['failure'] = safe_failure(error, getattr(session, 'failure_stage', stage)
                                             if stage == 'session_create' else stage)
            raise
        finally:
            if session is not None:
                session.close()
            with self.lock:
                self.active_session = None
                row['wall_s']=round(time.monotonic()-started,3)

    def start(self):
        relay = self;self.started = time.monotonic()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def error(self,status,kind):
                data=json.dumps({'error':{'type':'local_cli_transport','message':kind}}).encode()
                self.send_response(status);self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            def do_POST(self):
                self.connection.settimeout(min(10,relay.timeout))
                if self.path != '/v1/chat/completions':
                    return self.error(404,'route_disabled')
                if not hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+relay.token):
                    return self.error(401,'local_authentication')
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if self.headers.get('Transfer-Encoding') or not 0 < size <= relay.max_input_bytes:
                        return self.error(413,'request_byte_limit')
                    raw=self.rfile.read(size)
                    if len(raw)!=size:
                        return self.error(400,'short_request')
                    payload=json.loads(raw);request_contract(payload,relay.model)
                except (ValueError,TypeError,OSError):
                    return self.error(400,'invalid_or_unsupported_request')
                if not relay.forward_lock.acquire(blocking=False):
                    return self.error(409,'one_request_at_a_time')
                try:
                    result=relay.invoke(payload)
                except (TransportError,ProviderError,OSError,KeyError):
                    return self.error(502,'inference_or_budget_stopped')
                finally:
                    relay.forward_lock.release()
                if payload.get('stream'):
                    self.send_response(200);self.send_header('Content-Type','text/event-stream');self.end_headers()
                    choice=result['choices'][0];delta=copy.deepcopy(choice['message'])
                    if delta.get('tool_calls'):
                        delta['tool_calls'][0]['index']=0
                    base={k:result[k] for k in ('id','created','model')};base['object']='chat.completion.chunk'
                    chunks=[{**base,'choices':[{'index':0,'delta':delta,'finish_reason':None}]},
                        {**base,'choices':[{'index':0,'delta':{},'finish_reason':choice['finish_reason']}]}]
                    if result.get('usage'):
                        chunks.append({**base,'choices':[],'usage':result['usage']})
                    for chunk in chunks:
                        self.wfile.write(('data: '+json.dumps(chunk)+'\n\n').encode())
                    self.wfile.write(b'data: [DONE]\n\n')
                else:
                    data=json.dumps(result).encode();self.send_response(200);self.send_header('Content-Type','application/json')
                    self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        return f'http://127.0.0.1:{self.server.server_port}/v1'

    def close(self):
        with self.lock:
            active = self.active_session
            self.active_session = None
        if active is not None:
            active.close()
        if self.server is not None:
            self.server.shutdown();self.server.server_close();self.thread.join(timeout=3);self.server=None
