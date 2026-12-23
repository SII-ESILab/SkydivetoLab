"""Loopback, credential-isolating request gate for a bounded construction run.

Counts every forwarded HTTP attempt, including client/SDK retries. It bounds
request bytes and requested output tokens, NOT dollar spend or exact input tokens.
Only the gate holds the provider key; the child gets an ephemeral local token.
"""
import copy
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import threading
import time
from urllib.parse import urlsplit


class GateError(ValueError):
    pass


def measured_usage(value):
    if not isinstance(value, dict):
        return None
    result = {}
    for key, aliases in [('input_tokens', ['input_tokens', 'prompt_tokens']),
                         ('output_tokens', ['output_tokens', 'completion_tokens']),
                         ('total_tokens', ['total_tokens'])]:
        for name in aliases:
            number = value.get(name)
            if type(number) is int and number >= 0:
                result[key] = number
                break
    return result or None


class ResponseAudit:
    """Observe bounded JSON/SSE bytes without retaining generated text in a log."""
    def __init__(self, streaming, protocol, limit=2*1024*1024):
        self.streaming, self.protocol, self.limit = streaming, protocol, limit
        self.buffer = b''
        self.usage = None
        self.terminal = None
        self.data = []

    def inspect(self, value):
        if not isinstance(value, dict):
            return
        body = value.get('response') if isinstance(value.get('response'), dict) else value
        usage = measured_usage(body.get('usage'))
        if usage is not None:
            self.usage = usage
        kind = value.get('type')
        status = body.get('status')
        if kind in ('response.completed', 'response.failed', 'response.incomplete', 'error'):
            self.terminal = kind
        elif self.protocol == 'responses' and status in ('completed', 'failed', 'incomplete'):
            self.terminal = 'response.'+status
        elif self.protocol == 'chat_completions':
            for choice in value.get('choices', []):
                if isinstance(choice, dict) and choice.get('finish_reason'):
                    self.terminal = 'chat.'+str(choice['finish_reason'])

    def feed(self, chunk):
        self.buffer += chunk
        if len(self.buffer) > self.limit:
            raise GateError('response_frame_limit')
        if not self.streaming:
            return
        while b'\n' in self.buffer:
            line, self.buffer = self.buffer.split(b'\n', 1)
            line = line.rstrip(b'\r')
            if line.startswith(b'data:'):
                self.data.append(line[5:].lstrip(b' '))
                if sum(map(len, self.data)) > self.limit:
                    raise GateError('response_frame_limit')
            elif not line and self.data:
                raw = b'\n'.join(self.data)
                self.data.clear()
                if raw != b'[DONE]':
                    try:
                        self.inspect(json.loads(raw))
                    except (ValueError, UnicodeError):
                        raise GateError('invalid_response_event') from None

    def finish(self):
        if self.streaming:
            # Unterminated SSE events are not accepted as proof of completion.
            if self.buffer.strip() or self.data:
                raise GateError('interrupted_response')
        else:
            try:
                self.inspect(json.loads(self.buffer))
            except (ValueError, UnicodeError):
                raise GateError('invalid_response_json') from None
        if self.terminal is None:
            raise GateError('interrupted_response')


class ModelBudgetGate:
    def __init__(self, provider, model, max_requests=12, max_input_bytes=131072,
                 max_output_tokens=2048, timeout=60, max_response_bytes=16*1024*1024):
        endpoint = urlsplit(provider['base_url'])
        if (endpoint.scheme not in ('http', 'https') or not endpoint.hostname or
                endpoint.username or endpoint.password or endpoint.query or endpoint.fragment):
            raise ValueError('Invalid provider endpoint')
        if endpoint.scheme != 'https' and endpoint.hostname not in ('127.0.0.1', '::1', 'localhost'):
            raise ValueError('Remote endpoints require HTTPS')
        if provider['protocol'] not in ('responses', 'chat_completions'):
            raise ValueError('Unsupported protocol')
        if not 1 <= max_requests <= 100 or not 1024 <= max_input_bytes <= 1048576:
            raise ValueError('Invalid request budget')
        if not 16 <= max_output_tokens <= 16384 or not 1 <= timeout <= 120:
            raise ValueError('Invalid output or timeout budget')
        self.provider, self.model, self.endpoint = provider, model, endpoint
        self.max_requests, self.max_input_bytes = max_requests, max_input_bytes
        self.max_output_tokens, self.timeout = max_output_tokens, timeout
        self.max_response_bytes = max_response_bytes
        self.token = secrets.token_urlsafe(32)
        self.lock, self.forward_lock = threading.Lock(), threading.Lock()
        self.rows, self.blocked, self.rejected = [], None, 0
        self.server = None

    def payload(self, value):
        if not isinstance(value, dict) or value.get('model') != self.model:
            raise GateError('model_mismatch')
        if value.get('background') or value.get('previous_response_id') or value.get('conversation'):
            raise GateError('server_side_context_disabled')
        for tool in value.get('tools', []):
            if not isinstance(tool, dict) or tool.get('type') != 'function':
                raise GateError('hosted_tools_disabled')
        body = copy.deepcopy(value)
        field = 'max_output_tokens' if self.provider['protocol'] == 'responses' else 'max_completion_tokens'
        limits = [body.pop(k) for k in ('max_tokens', 'max_completion_tokens', 'max_output_tokens') if k in body]
        if any(type(n) is not int or n < 16 for n in limits):
            raise GateError('invalid_output_limit')
        body[field] = min([self.max_output_tokens]+limits)
        if body.get('stream') and self.provider['protocol'] == 'chat_completions':
            body['stream_options'] = {**body.get('stream_options', {}), 'include_usage': True}
        return body

    def snapshot(self):
        with self.lock:
            return {'schema': 'skydivetolab.model-budget-gate.v1',
                    'max_requests': self.max_requests, 'forwarded_attempts': len(self.rows),
                    'max_input_bytes_per_request': self.max_input_bytes,
                    'max_output_tokens_per_request': self.max_output_tokens,
                    'rejected_local_requests': self.rejected, 'stop_reason': self.blocked,
                    'dollar_cap': None, 'exact_input_token_cap': None,
                    'attempts': copy.deepcopy(self.rows)}

    def start(self):
        gate = self
        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.0'
            def log_message(self, *args):
                pass
            def error(self, status, kind):
                with gate.lock:
                    gate.rejected += 1
                data = json.dumps({'error': {'type': 'local_budget_gate', 'message': kind}}).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            def do_GET(self):
                self.error(405, 'post_only')
            def do_POST(self):
                self.connection.settimeout(gate.timeout)
                route = '/responses' if gate.provider['protocol'] == 'responses' else '/chat/completions'
                if self.path != '/v1'+route:
                    return self.error(404, 'route_disabled')
                if not hmac.compare_digest(self.headers.get('Authorization', ''), 'Bearer '+gate.token):
                    return self.error(401, 'local_authentication')
                try:
                    size = int(self.headers.get('Content-Length', '0'))
                    if self.headers.get('Transfer-Encoding') or not 0 < size <= gate.max_input_bytes:
                        return self.error(413, 'request_byte_limit')
                    raw = self.rfile.read(size)
                    if len(raw) != size:
                        raise GateError('short_request')
                    payload = gate.payload(json.loads(raw))
                    encoded = json.dumps(payload).encode()
                    if len(encoded) > gate.max_input_bytes:
                        return self.error(413, 'request_byte_limit')
                except (ValueError, TypeError, UnicodeError, OSError):
                    return self.error(400, 'invalid_or_disallowed_request')
                if not gate.forward_lock.acquire(blocking=False):
                    return self.error(409, 'one_request_at_a_time')
                conn, sent_headers, row, audit = None, False, None, None
                try:
                    with gate.lock:
                        if gate.blocked or len(gate.rows) >= gate.max_requests:
                            gate.blocked = gate.blocked or 'request_budget'
                            reject = True
                        else:
                            reject = False
                            row = {'attempt':len(gate.rows)+1, 'request_bytes':size,
                                   'output_limit':payload['max_output_tokens' if gate.provider['protocol']=='responses' else 'max_completion_tokens'],
                                   'http_status':None, 'usage':None, 'terminal':None, 'outcome':'in_flight'}
                            gate.rows.append(row)
                    if reject:
                        return self.error(429, 'budget_stopped')
                    start = time.monotonic()
                    cls = http.client.HTTPSConnection if gate.endpoint.scheme == 'https' else http.client.HTTPConnection
                    conn = cls(gate.endpoint.hostname, gate.endpoint.port, timeout=gate.timeout)
                    conn.request('POST', gate.endpoint.path.rstrip('/')+route, body=encoded,
                                 headers={'Authorization':'Bearer '+gate.provider['api_key'],
                                          'Content-Type':'application/json', 'Accept-Encoding':'identity'})
                    response = conn.getresponse()
                    row['http_status'] = response.status
                    if not 200 <= response.status < 300:
                        # Never follow redirects, relay provider bodies, or retry here.
                        raise GateError('provider_http_'+str(response.status))
                    content_type = response.getheader('Content-Type', '')
                    streaming = bool(payload.get('stream'))
                    if streaming and not content_type.startswith('text/event-stream'):
                        raise GateError('unexpected_stream_content_type')
                    audit = ResponseAudit(streaming, gate.provider['protocol'])
                    self.send_response(response.status)
                    self.send_header('Content-Type', 'text/event-stream' if streaming else 'application/json')
                    self.end_headers()
                    sent_headers = True
                    total = 0
                    while True:
                        chunk = response.read1(65536)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > gate.max_response_bytes or time.monotonic()-start > gate.timeout:
                            raise GateError('response_budget')
                        audit.feed(chunk)
                        self.wfile.write(chunk)
                        self.wfile.flush()
                    audit.finish()
                    row.update(usage=audit.usage, terminal=audit.terminal, response_bytes=total)
                    if audit.usage is None or not all(k in audit.usage for k in ('input_tokens', 'output_tokens')):
                        raise GateError('usage_missing_or_partial')
                    if audit.terminal not in ('response.completed', 'chat.stop', 'chat.tool_calls'):
                        raise GateError('generation_not_completed')
                    row['outcome'] = 'completed'
                except (OSError, http.client.HTTPException, GateError) as exc:
                    kind = str(exc) if isinstance(exc, GateError) else 'transport_or_client_error'
                    if row is not None:
                        with gate.lock:
                            if audit is not None:
                                row.update(usage=audit.usage, terminal=audit.terminal)
                            row['outcome'] = kind
                            gate.blocked = kind
                    if not sent_headers:
                        self.error(502, 'provider_or_budget_stopped')
                finally:
                    if conn:
                        conn.close()
                    if row is not None:
                        row['wall_s'] = round(time.monotonic()-start, 3)
                    gate.forward_lock.release()
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return 'http://127.0.0.1:'+str(self.server.server_port)+'/v1'

    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=2)
