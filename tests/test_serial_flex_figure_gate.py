"""Synthetic temporary coverage/budget/privacy boundaries; no model requests."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import build_serial_flex_comparison as figure


class FlexPlanningFigureChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        (self.root/'docs/evaluation').mkdir(parents=True);(self.root/'dist/research').mkdir(parents=True);(self.root/'research').mkdir()
        for name in [figure.STUDY,*figure.COHORTS.values()]:
            shutil.copy2(figure.ROOT/'docs/evaluation'/f'{name}.json',self.root/'docs/evaluation'/f'{name}.json')
        self.data={condition:{'cohort':cohort,'planned_cells':6,'complete':False,'publication_reviewed':False,
            'running_attempts':[],'attempts':[],'plan_sha256':figure.sha(self.root/'docs/evaluation'/f'{cohort}.json'),
            'review_sha256':'a'*64,'evaluated_implementation_commit':'b'*40} for condition,cohort in figure.COHORTS.items()}
        self.override=patch.object(figure,'ROOT',self.root);self.override.start()

    def tearDown(self):self.override.stop();self.temp.cleanup()

    def row(self,condition,model=None,seed=701,status='submitted',outcome=True):
        return {'task_id':'serial-flex','model_requested':model or figure.MODELS[0],'scene_seed':seed,'memory_chars':0,
            'agent_method':'codex-session-screen-json-v2' if condition=='direct' else 'codex-session-screen-plan-act-v1',
            'planning_interval':0 if condition=='direct' else 8,'status':status,'outcome':outcome,
            'requests':12 if condition=='direct' else 13,'planner_requests':0 if condition=='direct' else 1,
            'worker_requests':12,'submitted_wall_s':10 if status=='submitted' else None}

    def write(self,public=False):
        for condition,cohort in figure.COHORTS.items():
            (self.root/(f'dist/research/{cohort}.json' if public else f'research/{cohort}-results.json')).write_text(json.dumps(self.data[condition]))

    def full(self):
        for condition in self.data:
            self.data[condition].update(complete=True,publication_reviewed=True,
                attempts=[self.row(condition,m,s) for m in figure.MODELS for s in figure.SEEDS])

    def test_unfinished_preview_does_not_invent_failures_or_paired_times(self):
        self.data['direct']['attempts']=[self.row('direct')]
        self.data['plan-act']['attempts']=[self.row('plan-act',status='infrastructure_error',outcome=None)]
        self.write();data=figure.load(preview=True)
        self.assertFalse(data['complete']);self.assertEqual(data['completed_cells'],2)
        self.assertEqual(data['paired_outcomes'][0]['category'],'unobserved_or_infrastructure')
        self.assertIsNone(data['paired_outcomes'][0]['policy_request_delta_planner_minus_direct'])
        unknown=data['groups'][1];self.assertEqual(unknown['infrastructure'],1);self.assertEqual(unknown['scored'],0)
        self.assertIsNone(unknown['success_rate']);self.assertIsNone(unknown['wilson95'])
        sensitivity=data['missing_outcome_sensitivity']
        self.assertEqual(sensitivity['success_fraction_bounds'],[.5,1.0])
        self.assertFalse(sensitivity['imputed_outcomes']);self.assertEqual(sensitivity['actual_starts'],2)

    def test_flags_cannot_replace_exact_coverage_and_no_outputs_on_refusal(self):
        for value in self.data.values():value.update(complete=True,publication_reviewed=True)
        self.write(public=True)
        with self.assertRaisesRegex(ValueError,'matched cells'):figure.build()
        self.assertFalse((self.root/'dist/media').exists());self.assertFalse((self.root/'paper').exists())
        self.full();self.data['direct']['publication_reviewed']=False;self.write(public=True)
        with self.assertRaisesRegex(ValueError,'publication-reviewed'):figure.load()

    def test_frozen_binding_duplicate_condition_and_budget_tampering_rejected(self):
        self.full();original=copy.deepcopy(self.data)
        self.data['direct']['plan_sha256']='c'*64;self.write(public=True)
        with self.assertRaisesRegex(ValueError,'bindings'):figure.load()
        self.data=copy.deepcopy(original);self.data['direct']['attempts'][1]=self.data['direct']['attempts'][0];self.write(public=True)
        with self.assertRaisesRegex(ValueError,'duplicate'):figure.load()
        self.data=copy.deepcopy(original);self.data['plan-act']['attempts'][0]['planning_interval']=0;self.write(public=True)
        with self.assertRaisesRegex(ValueError,'Condition'):figure.load()
        self.data=copy.deepcopy(original);self.data['plan-act']['attempts'][0]['requests']=12;self.write(public=True)
        with self.assertRaisesRegex(ValueError,'accounting'):figure.load()

    def test_unsubmitted_failure_is_scored_but_has_no_invented_submission_time(self):
        self.full();self.data['direct']['attempts'][0]=self.row('direct',status='unsubmitted',outcome=False);self.write(public=True)
        data=figure.load();self.assertTrue(data['complete']);group=data['groups'][0]
        self.assertEqual((group['scored'],group['successes'],group['submitted_time_n']),(3,2,2))
        pair=data['paired_outcomes'][0];self.assertEqual(pair['category'],'planner_only_passed')
        self.assertIsNone(pair['submitted_wall_delta_planner_minus_direct_s'])
        self.assertEqual(pair['policy_request_delta_planner_minus_direct'],1)
        self.assertEqual(data['attempts'][0]['unassigned_reserved_requests'],0)
        # A known unsubmitted failure is scored as failure, not missing.
        self.assertEqual(data['missing_outcome_sensitivity']['success_fraction_bounds'],[11/12,11/12])
        self.assertEqual(data['missing_outcome_sensitivity']['unknown_outcomes'],0)


if __name__=='__main__':unittest.main()
