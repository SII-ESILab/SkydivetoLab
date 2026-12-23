"""Denominator, suspension and export-boundary regressions; no model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import collect_model_results as collector


class MatrixAudit(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        (self.root/'docs/evaluation').mkdir(parents=True)
        self.plan={'models':['terra','luna'],'tasks':['eds'],'repeats':[1,2],
                   'implementation_sha256':{'scripts/run_api_trial.py':'frozen'}}
        (self.root/'docs/evaluation/cohort.json').write_text(json.dumps(self.plan))
        self.a=self.attempt('terra1','terra',1,'unsubmitted',False)
        self.b=self.attempt('terra2','terra',2,'unsubmitted',False)
        self.c=self.attempt('luna1','luna',1,'infrastructure_error',None)
        self.closure={'cohort':'cohort','suspended_models':['luna'],'infrastructure_attempts':['luna1']}

    def tearDown(self):self.temp.cleanup()

    def attempt(self,name,model,repeat,status,outcome):
        folder=self.root/'evidence/private/api-batch'/name;folder.mkdir(parents=True)
        raw={'attempt_id':name,'model_requested':model,'task_id':'eds','repeat':repeat,
             'cohort':'cohort','status':status,'outcome':outcome,'trial_kind':'agent_trial',
             'harness_sha256':'frozen','agent_method':'screen','requests':1}
        (folder/'attempt.json').write_text(json.dumps(raw));return folder

    def test_suspension_keeps_incomplete_coverage_and_unknown_outcome(self):
        with patch.object(collector,'ROOT',self.root):data,_=collector.collect('cohort',self.closure)
        self.assertFalse(data['complete']);self.assertTrue(data['publication_ready'])
        self.assertEqual((data['planned_cells'],data['completed_cells'],data['not_started_cells']),(4,3,1))
        luna=next(g for g in data['groups'] if g['model_requested']=='luna')
        self.assertEqual(luna['scored_attempts'],0);self.assertIsNone(luna['success_rate'])
        self.assertEqual(data['attempts'][0].get('outcome') is None,True)  # sorted luna1 first

    def test_cannot_hide_unattempted_available_model_cells(self):
        (self.b/'attempt.json').unlink()
        with patch.object(collector,'ROOT',self.root),self.assertRaisesRegex(ValueError,'outside documented'):
            collector.collect('cohort',self.closure)

    def test_infrastructure_failure_cannot_be_scored_as_task_failure(self):
        p=self.c/'attempt.json';d=json.loads(p.read_text());d['outcome']=False;p.write_text(json.dumps(d))
        with patch.object(collector,'ROOT',self.root),self.assertRaisesRegex(ValueError,'invented outcome'):
            collector.collect('cohort',self.closure)

    def test_policy_text_is_not_exported_and_missing_usage_is_not_zero(self):
        (self.a/'trace.jsonl').write_text(json.dumps({'request_wall_s':1.0,'usage':{},'text':'calibration-secret-text'})+'\n')
        with patch.object(collector,'ROOT',self.root):data,_=collector.collect('cohort')
        row=next(r for r in data['attempts'] if r['attempt_id']=='terra1')
        self.assertIsNone(row['reported_input_tokens']);self.assertFalse(row['usage_complete'])
        self.assertNotIn('calibration-secret-text',json.dumps(data))

    def test_changed_budget_cannot_enter_frozen_comparison(self):
        self.plan['budget_s']=180
        (self.root/'docs/evaluation/cohort.json').write_text(json.dumps(self.plan))
        with patch.object(collector,'ROOT',self.root),self.assertRaisesRegex(ValueError,'frozen setting: budget_s'):
            collector.collect('cohort')

    def test_new_service_readiness_requirement_cannot_be_satisfied_by_pixel_variance(self):
        self.plan.update(require_service_preflight=True,catalog_sha256='current-catalog')
        (self.root/'docs/evaluation/cohort.json').write_text(json.dumps(self.plan))
        with patch.object(collector,'ROOT',self.root),self.assertRaisesRegex(ValueError,'service readiness'):
            collector.collect('cohort')
        for folder in (self.a,self.b,self.c):
            path=folder/'attempt.json';raw=json.loads(path.read_text())
            raw['service_preflight']={'status':'ready','catalog_sha256':'current-catalog',
                'frontend_assets_match':True,'original_instrument_page_available':True}
            path.write_text(json.dumps(raw))
        with patch.object(collector,'ROOT',self.root):data,_=collector.collect('cohort')
        self.assertEqual(data['attempts'][0]['service_preflight']['status'],'ready')

    def test_guidance_requires_the_frozen_content_hash(self):
        self.plan['guidance_sha256_by_task']={'eds':'correct-notes-hash'}
        (self.root/'docs/evaluation/cohort.json').write_text(json.dumps(self.plan))
        with patch.object(collector,'ROOT',self.root),self.assertRaisesRegex(ValueError,'frozen guidance'):
            collector.collect('cohort')

    def test_library_trials_require_separate_frozen_plan_and_keep_provenance(self):
        # Synthetic records exercise the collector only; no generation or model call.
        self.plan['models']=['terra'];self.plan['agent_method']='codex-session-resource-library-v1'
        self.plan['library_sha256_by_task']={'eds':'0'*64}
        self.plan['implementation_sha256'].update({'scripts/sciencecua_library.py':'adapter','scripts/eval_codex_session.py':'backend'})
        (self.c/'attempt.json').unlink()
        for folder in (self.a,self.b):
            path=folder/'attempt.json';raw=json.loads(path.read_text())
            raw.update(agent_method=self.plan['agent_method'],guidance='resource-to-skill-query',library_sha256='0'*64,
                       library_kind='upstream_constructed',library_lookups=2,library_adapter_sha256='adapter',
                       policy_backend_sha256='backend',screen_only=False,observation_channels=['screenshots','frozen_documentation_lookup'],
                       execution_guided_evolution=False,full_sciencecua_reproduction=False)
            path.write_text(json.dumps(raw))
        (self.root/'docs/evaluation/cohort.json').write_text(json.dumps(self.plan))
        with patch.object(collector,'ROOT',self.root):data,_=collector.collect('cohort')
        self.assertTrue(data['complete']);self.assertEqual(data['attempts'][0]['library_sha256'],'0'*64)
        self.assertIs(data['attempts'][0]['full_sciencecua_reproduction'],False)
        path=self.a/'attempt.json';raw=json.loads(path.read_text());raw['library_sha256']='1'*64;path.write_text(json.dumps(raw))
        with patch.object(collector,'ROOT',self.root),self.assertRaisesRegex(ValueError,'separately frozen library'):
            collector.collect('cohort')
        raw['library_sha256']='0'*64;raw['library_kind']='synthetic_fixture';path.write_text(json.dumps(raw))
        with patch.object(collector,'ROOT',self.root),self.assertRaisesRegex(ValueError,'provenance'):
            collector.collect('cohort')


if __name__=='__main__':unittest.main()
