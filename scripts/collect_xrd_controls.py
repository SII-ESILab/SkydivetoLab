"""Summarize all three prespecified XRD controls; no agent scores are generated."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CONTROL_IDS={
    'change-angle':'20261218T204612-xrd-control-change-angle-d1cb27',
    'omit-angle':'20261218T204804-xrd-control-omit-angle-5d708d',
    'lower-bound-noop':'20261218T204956-xrd-control-lower-bound-noop-26bffe',
}


def collect(publish=False):
    rows=[];exports={}
    for condition,control_id in CONTROL_IDS.items():
        folder=ROOT/'evidence/private/api-batch'/control_id
        manifest=json.loads((folder/'control.json').read_text())
        record=json.loads((folder/'record.json').read_text())
        if manifest['status']!='submitted' or record['metadata']['trial_kind']!='development':
            raise ValueError('A declared control did not submit as development')
        if manifest['outcome']!=record['evaluation']['success']:raise ValueError('Outcome mismatch')
        steps=record['upstream']['steps'];s4=[s for s in steps if s.get('subtask_id')=='S4']
        scan=next(s for s in steps if s.get('subtask_id')=='S7')
        name='development-'+control_id+'.json';encoded=json.dumps(record,indent=2)+'\n';exports[name]=encoded
        rows.append({'control_id':control_id,'condition':condition,'trial_kind':'development','model_invocations':0,
            'record_url':'./records/'+name,'record_sha256':hashlib.sha256(encoded.encode()).hexdigest(),
            'success':record['evaluation']['success'],'required':record['evaluation']['required'],
            'passed':record['evaluation']['passed'],'S4_clicked':bool(s4),
            'S4_selector':s4[0]['target']['dom_selector'] if s4 else None,
            'start_angle_before_click':s4[0]['state_snapshot']['start_angle'] if s4 else None,
            'start_angle_before_scan':scan['state_snapshot']['start_angle'],
            'end_angle_before_scan':scan['state_snapshot']['end_angle'],
            'source_actions':manifest['source_actions'],'prespecified_expected':manifest['expected']})
    data={'schema':'skydivetolab.xrd-grader-controls.v1','controls':rows,
        'interpretation':'Declared S4 success can latch on an enabled angle-button click even when the lower-bound value is unchanged. The separate state-grounding diagnostic is different from the task-completion latch. Do not describe S4 as proof of an actual angle change or scientific validity.',
        'scope':'Deterministic development controls derived from a recorded pixel-action sequence; not agent evaluations or independent human reference times. Original grader and simulator code remain unchanged.',
        'failed_ui_session':'An earlier CUA normal-UI session reached a completed scan but browser input transport failed before Save/Submit. It produced no submitted result and is not counted among these controls.'}
    path=ROOT/('dist/research/xrd-s4-controls-20261219.json' if publish else 'research/xrd-s4-controls-20261219.json')
    path.write_text(json.dumps(data,indent=2)+'\n')
    if publish:
        index_path=ROOT/'dist/records/index.json';index=json.loads(index_path.read_text())
        for name,encoded in exports.items():
            (ROOT/'dist/records'/name).write_text(encoded);(ROOT/'evidence'/name).write_text(encoded)
            if './records/'+name not in index['records']:index['records'].append('./records/'+name)
        index_path.write_text(json.dumps(index,indent=2)+'\n')
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--publish',action='store_true');a=p.parse_args()
    d=collect(a.publish);print(json.dumps({'controls':len(d['controls']),'published':a.publish}))
