"""Screenshot-policy adapter using an explicitly supplied Codex CLI/login.

This is an agent-under-test backend, not project-work delegation. The policy has
no shell, web, MCP or multi-agent tools and receives no source or grader state.
"""
import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile

from eval_model_api import ProviderError
from run_instrument_trial import stop


def infer_cli(provider, model, instructions, prompt, image, max_tokens=None, timeout=40):
    env = os.environ.copy()
    env['CODEX_HOME'] = provider['codex_home']
    # Use the existing ChatGPT login, not an unrelated shell gateway/API key.
    for key in ['CODEX_API_KEY','OPENAI_API_KEY']:
        env.pop(key,None)
    root = Path(provider['trace_root'])
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='skydivetolab-policy-') as empty:
        work = Path(empty)
        shot = work/'screen.png'; shot.write_bytes(base64.b64decode(image.split(',',1)[1]))
        command = [provider['binary'],'exec','--ignore-user-config','--ephemeral',
                   '--skip-git-repo-check','--sandbox','read-only','--disable','shell_tool',
                   '--disable','unified_exec','--disable','multi_agent','-c','web_search="disabled"',
                   '-c','model_reasoning_effort="low"','--model',model,'--json',
                   '--image',str(shot),'--output-last-message',str(work/'answer.json'),'-']
        turn = len(list(root.glob('call-*.jsonl')))
        with (root/f'call-{turn:03}.jsonl').open('w') as output, (root/f'call-{turn:03}.log').open('w') as errors:
            process = subprocess.Popen(command,cwd=work,env=env,stdin=subprocess.PIPE,
                                       stdout=output,stderr=errors,text=True,start_new_session=True)
            try:
                process.communicate(instructions+'\n\n'+prompt+'\nDo not invoke any tools.',timeout=timeout)
            except subprocess.TimeoutExpired:
                stop(process)
                raise ProviderError('codex_cli_timeout') from None
        events=[]
        for line in (root/f'call-{turn:03}.jsonl').read_text().splitlines():
            try: events.append(json.loads(line))
            except ValueError: continue
        for event in events:
            item=event.get('item',{})
            if event.get('type','').startswith('item.') and item.get('type') not in ('agent_message','reasoning'):
                raise ProviderError('policy_used_disallowed_tool')
        if process.returncode or not (work/'answer.json').exists():
            messages=json.dumps([x for x in events if x.get('type') in ('error','turn.failed')]).lower()
            kind=('model_access' if 'model_not_found' in messages else
                  'rate_or_quota' if any(x in messages for x in ['usage limit','quota','rate limit']) else 'codex_cli_error')
            raise ProviderError(kind)
        completed=next((x for x in reversed(events) if x.get('type')=='turn.completed'),{})
        return {'text':(work/'answer.json').read_text(),'usage':completed.get('usage',{}),
                'model_returned':None,'response_id':None,'status':'completed',
                'identity_note':'Requested CLI model; no independent internal model identity returned'}
