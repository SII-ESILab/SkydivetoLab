"""Prepare an attributed XRD tutorial document for an unscored construction pilot.

Reads only the visible instruction-string file, never simulator or grader code.
No model invocation, network call or credential access occurs here.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re

COMMIT='1ce7e1bf49f8947d2b91142e573ce6ca653aea63'
SOURCE='simulator-master/static/simulator/xrd_simulator/js/XRD_instruction_steps.js'


def prepare(checkout, output):
    checkout=Path(checkout).resolve();output=Path(output).resolve()
    lock=json.loads((Path(__file__).resolve().parents[1]/'adapters/labosbench/assets.lock.json').read_text())
    if lock['commit']!=COMMIT:raise ValueError('Asset lock differs from pinned revision')
    source=checkout/SOURCE;data=source.read_bytes()
    expected=next(entry['sha'] for entry in lock['files'] if entry['path']==SOURCE)
    if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=expected:
        raise ValueError('Instruction source differs from pinned asset hash')
    text=data.decode();commit=COMMIT
    instructions=re.findall(r'^var instruction_step_\d+\s*=\s*"([^"]+)";',text,re.M)
    if len(instructions)!=7:raise ValueError('Unexpected instruction source structure')
    source_url=f'https://github.com/Su-ISE-2001/LABOSBENCH/blob/{COMMIT}/{SOURCE}'
    document='<!doctype html><html lang="en"><meta charset="utf-8"><title>XRD visible tutorial instructions</title><body>'
    document+='<h1>XRD visible tutorial instructions</h1><p>Original visible tutorial text. This excerpt is not a complete instrument manual and contains no task checker, benchmark success identifiers, model traces or local audit findings.</p>'
    document+='<ol>'+''.join('<li>'+html.escape(line)+'</li>' for line in instructions)+'</ol>'
    document+='<h2>Provenance and attribution</h2><p>MyScope simulator material: Andres Vasquez / Microscopy Australia, CC BY 4.0. Distributed in the pinned LabOSBench source. Conversion to an HTML instruction excerpt by SkydivetoLab.</p>'
    document+='<p>Source: '+html.escape(source_url)+'</p><p>License: https://creativecommons.org/licenses/by/4.0/</p></body></html>\n'
    output.mkdir(parents=True,exist_ok=True);target=output/'xrd-visible-instructions.html'
    if target.exists() and target.read_text()!=document:raise FileExistsError('Preserve previous resource versions')
    target.write_text(document)
    manifest={'schema':'skydivetolab.resource-input.v1','stage':'Unscored construction input preparation',
        'upstream_commit':commit,'source_url':source_url,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'resource_file':target.name,'resource_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
        'instruction_count':len(instructions),'model_invocations':0,'grader_code_included':False,
        'scope':'Only seven visible tutorial instruction strings. Not a full manual, generated skill library, method reproduction or evaluation outcome.',
        'adaptation':'Preparation for a resource-to-skill construction pilot. This task has already been inspected; do not call it unseen.'}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkout',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    print(json.dumps(prepare(a.checkout,a.output),indent=2))
