"""Small Responses / OpenAI-compatible chat client for screenshot evaluations.

Credentials and raw provider errors never enter experiment artifacts. No automatic
retries: every attempted request is accounted for by the caller.
"""
import json
import http.client
import urllib.error
import urllib.request


class ProviderError(RuntimeError):
    def __init__(self, kind, status=None):
        super().__init__(kind)
        self.kind, self.status = kind, status


def request_json(provider, route, payload=None, timeout=40):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(provider['base_url'].rstrip('/') + '/' + route,
                                    data=data, headers={
        'Authorization': 'Bearer ' + provider['api_key'],
        'Content-Type': 'application/json', 'User-Agent': 'SkydivetoLab-evaluation/0.2'})
    # Never forward a credential to an unexpected redirect destination.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        kind = ('authentication' if error.code in (401, 403) else
                'rate_or_quota' if error.code == 429 else 'http_error')
        status = error.code
        error.close()
        raise ProviderError(kind, status) from None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, http.client.HTTPException):
        raise ProviderError('transport_or_response_error') from None


def infer(provider, model, instructions, prompt, image, max_tokens=512, timeout=40):
    if provider['protocol'] == 'responses':
        payload = {'model': model, 'instructions': instructions, 'max_output_tokens': max_tokens,
                   'input': [{'role': 'user', 'content': [
                       {'type': 'input_text', 'text': prompt},
                       {'type': 'input_image', 'image_url': image}]}]}
        result = request_json(provider, 'responses', payload, timeout)
        answer = '\n'.join(part.get('text', '') for item in result.get('output', [])
                           if item.get('type') == 'message' for part in item.get('content', [])
                           if part.get('type') == 'output_text')
    else:
        payload = {'model': model, 'max_tokens': max_tokens, 'messages': [
            {'role': 'system', 'content': instructions},
            {'role': 'user', 'content': [{'type': 'text', 'text': prompt},
                                        {'type': 'image_url', 'image_url': {'url': image}}]}]}
        result = request_json(provider, 'chat/completions', payload, timeout)
        answer = result.get('choices', [{}])[0].get('message', {}).get('content', '') or ''
    return {'text': answer, 'usage': result.get('usage', {}), 'model_returned': result.get('model'),
            'response_id': result.get('id'), 'status': result.get('status')}


def parse_action(text):
    text = text.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
    action = json.loads(text)
    if not isinstance(action, dict) or action.get('action') not in {
            'click', 'double_click', 'move', 'drag', 'scroll', 'key', 'type', 'wait', 'done'}:
        raise ValueError('Invalid action')
    return action
