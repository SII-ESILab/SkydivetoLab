"""Offline audit of the pinned constructor's task-category coverage.

Reads retained construction artifacts; performs no inference or network access.
Reports IDs, counts, source titles and hashes, never model reasoning or raw text.
The upstream validation function is used unchanged, not reimplemented here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

COMMIT = '5abfe956dcc7030556896d21f0c3a26442fb0e4b'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_artifact(run, artifact_id):
    meta = json.loads((run/'artifacts/meta'/f'{artifact_id}.json').read_text())
    path = (run/meta['relative_path']).resolve()
    if run.resolve() not in path.parents or sha(path) != meta['sha256']:
        raise ValueError('Invalid artifact location or hash')
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', type=Path, required=True)
    parser.add_argument('--construction', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    revision = subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True).strip()
    dirty = subprocess.check_output(['git','-C',str(checkout),'status','--porcelain','--untracked-files=no'],text=True).strip()
    if revision != COMMIT or dirty:
        raise ValueError('The pinned upstream tracked source must remain unchanged')
    sys.path.insert(0, str(checkout))
    from app.models import CorpusSnapshot
    from app.knowledge_components.validation import task_category_evidence_index

    construction = args.construction.resolve()
    manifest = json.loads((construction/'manifest.json').read_text())
    runs = list((construction/'data/runs').iterdir())
    if len(runs) != 1:
        raise ValueError('Expected one retained upstream run')
    run = runs[0]
    state = json.loads((run/'state.json').read_text())
    corpus = CorpusSnapshot.model_validate(read_artifact(run, state['corpus_snapshot_artifact_id']))
    index = task_category_evidence_index({e.evidence_id:e for e in corpus.evidence}, corpus.evidence_trees)
    eligible = set().union(*index.values()) if index else set()
    readable = set()
    for line in (run/'audit.jsonl').read_text().splitlines():
        event = json.loads(line)
        payload = event.get('payload', {})
        if event.get('event_type') == 'knowledge_tool_observation' and payload.get('tool') in ('read_task_node','read_task_nodes'):
            observation = payload.get('observation', {})
            for node in observation.get('nodes', [observation]):
                readable.update(s['evidence_id'] for s in node.get('segments', []))
    root_text = []
    for tree in corpus.evidence_trees:
        root = next(n for n in tree.nodes if n.evidence_node_id == tree.root_node_id)
        root_ids = {e.evidence_id for e in corpus.evidence for ref in root.source_refs
                    if e.source_id == tree.source_id and e.source_part_id == ref.source_part_id
                    and e.start_offset < ref.end_offset and ref.start_offset < e.end_offset}
        root_text.append({'title':root.title, 'direct_char_count':root.direct_char_count,
                          'direct_evidence_ids':sorted(root_ids),
                          'ineligible_for_every_task_category':sorted(root_ids-eligible)})
    result = {'schema':'skydivetolab.construction-category-audit.v1',
              'stage':'Offline diagnostic; not a model call, benchmark score or causal ablation',
              'upstream_commit':revision,
              'validator_sha256':sha(checkout/'app/knowledge_components/validation.py'),
              'construction_manifest_sha256':sha(construction/'manifest.json'),
              'upstream_audit_sha256':sha(run/'audit.jsonl'),
              'corpus_sha256':sha(run/'artifacts/objects'/f"{state['corpus_snapshot_artifact_id']}.json"),
              'source_sha256':manifest['source_sha256'],
              'task_category_evidence_index':{k:sorted(v) for k,v in index.items()},
              'task_stage_read_evidence_ids':sorted(readable),
              'read_but_ineligible_for_every_category':sorted(readable-eligible),
              'root_direct_text':root_text,
              'limits':'A nonempty read-but-ineligible set establishes a category/structure restriction, not the sole cause of generation choices. No generated result or original source is changed.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x') as output:
        output.write(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__ == '__main__':
    main()
