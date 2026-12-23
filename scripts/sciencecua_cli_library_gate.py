"""Explicit intake checks for the adapted CLI construction ledger.

This gate does not generate a library or replace upstream/source review. A
valid ledger is provenance, not proof that its source-based skills are useful.
Synthetic construction is always ineligible through this intake path.
"""
import hashlib
import math
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
TRANSPORT='official-cli-structured-text-function-adaptation'
COMPONENTS=('scripts/run_sciencecua_cli_construction.py','scripts/sciencecua_cli_transport.py',
            'scripts/eval_codex_session.py','scripts/run_instrument_trial.py')


def validate_cli_ledger(construction, *, root=ROOT):
    gate=construction.get('transport_budget',{})
    if construction.get('synthetic_fixture') is not False or gate.get('synthetic_fixture') is not False:
        raise ValueError('Synthetic or unmarked CLI construction is ineligible')
    if (construction.get('construction_transport')!=TRANSPORT or
            gate.get('transport')!=TRANSPORT or gate.get('schema')!='skydivetolab.cli-construction-transport.v1'):
        raise ValueError('Unrecognized CLI construction transport')
    if construction.get('status')!='completed' or type(construction.get('exit_code')) is not int or construction['exit_code']!=0:
        raise ValueError('CLI construction process did not complete successfully')
    if (not isinstance(construction.get('inference_semantics'),str) or not construction['inference_semantics'].strip() or
            construction.get('generation_output_cap','missing') is not None or construction.get('dollar_cap','missing') is not None or
            construction.get('full_method_reproduction') is not False or construction.get('execution_guided_evolution') is not False):
        raise ValueError('Missing adaptation disclosure or unsupported method/cap claims')
    hex64=lambda value:isinstance(value,str) and re.fullmatch('[a-f0-9]{64}',value) is not None
    hashes=construction.get('implementation_sha256',{})
    if set(hashes)!=set(COMPONENTS) or any(
            not hex64(hashes[name]) or hashlib.sha256((root/name).read_bytes()).hexdigest()!=hashes[name]
            for name in COMPONENTS):
        raise ValueError('CLI adapter source hashes differ from reviewed implementation')
    if not hex64(construction.get('cli_binary_sha256')):
        raise ValueError('Missing CLI binary provenance')
    if gate.get('model_requested')!=construction.get('model') or not construction.get('model'):
        raise ValueError('Construction model and CLI ledger disagree')
    bounded=(('max_requests',1,100),('max_input_bytes',1024,1048576),
             ('max_return_chars_after_generation',1024,131072),('max_wall_s',1,1800),
             ('request_timeout_s',1,120))
    for name,minimum,maximum in bounded:
        if type(gate.get(name)) is not int or not minimum<=gate[name]<=maximum:
            raise ValueError('Invalid or absent CLI budget: '+name)
    if gate['request_timeout_s']>gate['max_wall_s'] or gate.get('stop_reason') is not None:
        raise ValueError('Stopped or inconsistent CLI budget')
    for name in ('max_output_tokens','dollar_cap','exact_input_token_cap','generation_output_cap'):
        if name not in gate or gate[name] is not None:
            raise ValueError('CLI transport cannot claim enforced token/dollar caps')
    if (gate.get('native_cli_tools') is not False or gate.get('function_execution')!='upstream application only' or
            gate.get('buffered_streaming') is not True or gate.get('internal_model_identity_verified') is not False):
        raise ValueError('Unsupported CLI execution or identity claims')
    if gate.get('request_count_scope')!='Forwarded construction HTTP requests / CLI turns; hidden internal CLI transport retries are not enumerated':
        raise ValueError('CLI request accounting scope must be explicit')
    calls=gate.get('attempts')
    if (not isinstance(calls,list) or not 1<=len(calls)<=gate['max_requests'] or
            gate.get('forwarded_attempts')!=len(calls)):
        raise ValueError('Missing or inconsistent CLI request ledger')
    for index,call in enumerate(calls,1):
        if (call.get('synthetic') or call.get('attempt')!=index or call.get('outcome')!='succeeded' or
                not hex64(call.get('request_sha256')) or not hex64(call.get('response_sha256')) or
                type(call.get('request_bytes')) is not int or not 1<=call['request_bytes']<=gate['max_input_bytes'] or
                type(call.get('wall_s')) not in (int,float) or not math.isfinite(call['wall_s']) or call['wall_s']<0 or
                call.get('finish_reason') not in ('stop','tool_calls')):
            raise ValueError('Unfinished, synthetic or invalid CLI request ledger')
        usage=call.get('usage')
        if usage is not None and (not isinstance(usage,dict) or not usage or
                set(usage)-{'prompt_tokens','completion_tokens','total_tokens'} or
                any(type(value) is not int or value<0 for value in usage.values()) or
                'total_tokens' in usage and (not {'prompt_tokens','completion_tokens'}<=set(usage) or
                    usage['total_tokens']!=usage['prompt_tokens']+usage['completion_tokens'])):
            raise ValueError('Invalid reported CLI usage; missing usage must remain unknown')
    return {name:gate.get(name) for name in ('schema','transport','max_requests','forwarded_attempts',
        'max_input_bytes','max_return_chars_after_generation','max_wall_s','request_timeout_s',
        'max_output_tokens','dollar_cap','exact_input_token_cap','generation_output_cap','request_count_scope')}
