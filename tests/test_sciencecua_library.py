"""Artifact provenance, retrieval boundaries and request protocol; zero model calls."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from sciencecua_library import freeze,FrozenLibrary,digest,canonical_digest,UPSTREAM_COMMIT,library_action_schema
from run_api_trial import dispatch_policy_action
from eval_codex_session import CodexScreenSession


class LibraryChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.export=self.root/'export'
        self.export.mkdir();(self.export/'audit').mkdir()
        self.construction=self.root/'construction.json';self.result=self.root/'result.json';self.review=self.root/'review.json'
        source_hash=hashlib.sha256(b'synthetic source; not a real generation').hexdigest()
        self.write(self.construction,{'synthetic_fixture':True,'stage':'SYNTHETIC FIXTURE ONLY; no construction invoked',
                   'status':'completed','commit':UPSTREAM_COMMIT,'model':'fixture-only',
                   'source_sha256':source_hash,'transport_budget':{'forwarded_attempts':1,'stop_reason':None,
                   'attempts':[{'outcome':'completed'}]}})
        self.write(self.result,{'run_id':'run_fixture','outcome':'succeeded'})
        entries=[]
        for kind,name,sid,title in [('skill','fixture-skill-setup','SK1','Prepare a reader'),('reference','fixture-reference-limits','REF1','Reader limits')]:
            folder=self.export/'entries'/name;folder.mkdir(parents=True)
            (folder/'SKILL.md').write_text('---\nname: '+name+'\ndescription: Fixture documentation only\n---\n# '+title+'\nClose the lid before calibration.\n')
            if kind=='reference':(folder/'content.md').write_text('Reader accepts 0.05 to 0.95 AU.\n'+'reference text\n'*1000)
            entries.append({'kind':kind,'source_id':sid,'title':title,'name':name,'description':'Fixture documentation only',
                            'entry_path':f'entries/{name}/SKILL.md','content_path':f'entries/{name}/content.md' if kind=='reference' else None})
        self.write(self.export/'manifest.json',{'schema_version':'codex-agent-entries.v1','run_id':'run_fixture','entry_count':2,
                   'skill_count':1,'reference_count':1,'entries':entries,'software_name':'Toy reader','target_version':'fixture'})
        self.write(self.export/'audit/skills.json',{'schema_version':'v8','run_id':'run_fixture','private_debug':'never exposed',
                   'evidence_manifest':[{'evidence_id':'E1','content_sha256':source_hash}],
                   'skills':[{'skill_id':'SK1','citations':[{'evidence_id':'E1'}]}],
                   'references':[{'reference_id':'REF1','citations':[{'evidence_id':'E1'}]}]})
        self.bind_review(source_hash);self.library_file=self.root/'frozen.json'

    def tearDown(self):self.temp.cleanup()
    def write(self,p,obj):p.write_text(json.dumps(obj))
    def bind_review(self,source_hash=None):
        old=json.loads(self.review.read_text()) if self.review.exists() else {}
        self.write(self.review,{'construction_manifest_sha256':digest(self.construction),'upstream_result_sha256':digest(self.result),
                   'upstream_manifest_sha256':digest(self.export/'manifest.json'),'upstream_audit_sha256':digest(self.export/'audit/skills.json'),
                   'reviewed_by':'synthetic test fixture','source_sha256':source_hash or old['source_sha256'],
                   'source_only':True,'no_evaluation_feedback':True,'approved_for_evaluation':True})
    def library(self):
        bundle=freeze(self.construction,self.result,self.export,self.review,fixture=True)
        self.write(self.library_file,bundle)
        return FrozenLibrary(self.library_file,validation_only=True)

    def test_zero_exit_does_not_substitute_for_upstream_success_or_real_requests(self):
        self.write(self.result,{'run_id':'run_fixture','outcome':'failed'})
        self.bind_review()
        with self.assertRaisesRegex(ValueError,'actually succeed'):self.library()
        self.write(self.result,{'run_id':'run_fixture','outcome':'succeeded'})
        construction=json.loads(self.construction.read_text());construction['transport_budget']['attempts']=[]
        self.write(self.construction,construction);self.bind_review()
        with self.assertRaisesRegex(ValueError,'request ledger'):self.library()

    def test_missing_citations_and_stale_reviews_block_freezing(self):
        audit=json.loads((self.export/'audit/skills.json').read_text());audit['skills'][0]['citations']=[{'evidence_id':'unknown'}]
        self.write(self.export/'audit/skills.json',audit)
        with self.assertRaisesRegex(ValueError,'review does not bind'):self.library()
        self.bind_review()
        with self.assertRaisesRegex(ValueError,'source citations'):self.library()

    def test_fixtures_and_modified_bundles_cannot_enter_evaluation(self):
        with self.assertRaisesRegex(ValueError,'Synthetic or unrecognized construction'):
            freeze(self.construction,self.result,self.export,self.review)
        self.library()
        with self.assertRaisesRegex(ValueError,'fixtures cannot enter'):FrozenLibrary(self.library_file)
        bundle=json.loads(self.library_file.read_text());bundle['entries'][0]['entry']+='changed'
        self.write(self.library_file,bundle)
        with self.assertRaisesRegex(ValueError,'library hash mismatch'):FrozenLibrary(self.library_file,validation_only=True)

    def test_metadata_and_export_paths_cannot_expand_lookup_scope(self):
        manifest_file=self.export/'manifest.json';manifest=json.loads(manifest_file.read_text())
        original=manifest['entries'][0]['description'];manifest['entries'][0]['description']='x'*1025
        self.write(manifest_file,manifest);self.bind_review()
        with self.assertRaisesRegex(ValueError,'Discovery metadata'):self.library()
        manifest['entries'][0]['description']=original;self.write(manifest_file,manifest)
        entry=self.export/manifest['entries'][0]['entry_path'];entry.unlink()
        outside=self.root/'outside.md';outside.write_text('not an exported document')
        entry.symlink_to(outside);self.bind_review()
        with self.assertRaisesRegex(ValueError,'escapes the exported run'):self.library()

    def test_lookup_is_bounded_and_does_not_expose_construction_audit(self):
        lib=self.library();catalog=lib.catalog();self.assertNotIn('never exposed',json.dumps(catalog))
        match=lib.request({'action':'library_search','text':'reader limits','kind':'reference'})['matches'][0]
        self.assertEqual(match['entry_id'],'fixture-reference-limits')
        chunk=lib.request({'action':'library_read','entry_id':match['entry_id'],'section':'content','offset':0})
        self.assertEqual(len(chunk['content']),6000);self.assertEqual(chunk['next_offset'],6000)
        for _ in range(10):lib.request({'action':'library_search','text':'reader'})
        with self.assertRaisesRegex(ValueError,'budget exhausted'):lib.request({'action':'library_search','text':'reader'})
        self.assertEqual(lib.lookups,12)

    def test_document_queries_never_move_the_pointer_and_invalid_queries_do_not_fall_back(self):
        lib=self.library();inputs=[]
        action,result=dispatch_policy_action(json.dumps({'action':'library_search','text':'reader'}),lib,inputs.append)
        self.assertTrue(result['matches']);self.assertEqual(inputs,[])
        with self.assertRaisesRegex(ValueError,'Unknown entry'):
            dispatch_policy_action(json.dumps({'action':'library_read','entry_id':'../../grader.json'}),lib,inputs.append)
        self.assertEqual(inputs,[]);self.assertEqual(lib.lookups,2)
        dispatch_policy_action('{"action":"click","x":50,"y":60}',lib,inputs.append)
        self.assertEqual(len(inputs),1)
        with self.assertRaises(ValueError):dispatch_policy_action('{"action":"library_search","text":"reader"}',None,inputs.append)

    def test_explicit_schema_hook_retains_one_request_per_lookup_turn(self):
        provider={'trace_root':str(self.root/'policy')};session=CodexScreenSession(provider,'fixture-model',response_schema=library_action_schema())
        session.process=True;session.thread_id='fixture-thread';requests=[]
        def rpc(method,params,deadline):requests.append((method,params));return {'turn':{'id':'turn_fixture'}}
        session._rpc=rpc
        messages=iter([{'method':'item/completed','params':{'item':{'type':'agentMessage','text':'{"action":"library_search","text":"reader","entry_id":null}'}}},
                       {'method':'turn/completed','params':{'turn':{'id':'turn_fixture','status':'completed'}}}])
        session._read=lambda deadline:next(messages)
        result=session.infer(provider,'fixture-model','fixture instructions','fixture prompt','data:image/png;base64,fixture')
        self.assertEqual(session.calls,1);self.assertEqual(len(requests),1)
        self.assertIn('library_search',requests[0][1]['outputSchema']['properties']['action']['enum'])
        self.assertNotIn('entry_id',json.loads(result['text']))
        self.assertIsNone(result['model_returned'])


if __name__=='__main__':unittest.main()
