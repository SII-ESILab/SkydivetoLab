"""Frozen plan boundaries only; synthetic files, no runtime or model calls."""
import copy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_xrd_resource_comparison as queue


class FrozenXrdPlanChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        (self.root/'runner.py').write_text('synthetic runner fixture')
        (self.root/'library.json').write_text('synthetic library fixture, not usable for inference')
        common={'tasks':['xrd-scan'],'models':['fixture-model'],'repeats':[1],
                'budget_s':180,'max_requests':40,'max_output_tokens':None,'reasoning_effort':'low',
                'implementation_sha256':{'runner.py':queue.digest(self.root/'runner.py')}}
        self.plans={'goal':{**copy.deepcopy(common),'agent_method':'codex-session-screen-json-v2'},
                    'library':{**copy.deepcopy(common),'agent_method':'codex-session-resource-library-v1',
                        'library_file':'library.json','library_file_sha256':queue.digest(self.root/'library.json'),
                        'library_sha256_by_task':{'xrd-scan':'b'*64}}}
        self.master={'planned_cells':2,'cells':[{'cohort':c,'task':'xrd-scan','model':'fixture-model','repeat':1} for c in self.plans]}

    def tearDown(self):self.temp.cleanup()

    def validate(self,master=None,plans=None):
        with patch.object(queue,'ROOT',self.root),patch('sciencecua_library.FrozenLibrary',return_value=SimpleNamespace(sha256='b'*64)):
            queue.validate(master or self.master,plans or self.plans)

    def test_complete_distinct_method_plan_is_accepted_offline(self):self.validate()

    def test_duplicate_or_missing_cells_and_wrong_methods_are_rejected(self):
        for cells in [self.master['cells'][:1],self.master['cells']+[self.master['cells'][0]]]:
            with self.assertRaises(ValueError):self.validate({**self.master,'cells':cells})
        plans=copy.deepcopy(self.plans);plans['library']['agent_method']='codex-session-screen-json-v2'
        with self.assertRaises(ValueError):self.validate(plans=plans)

    def test_source_library_and_budget_drift_are_rejected_before_inference(self):
        plans=copy.deepcopy(self.plans);plans['goal']['budget_s']=181
        with self.assertRaises(ValueError):self.validate(plans=plans)
        (self.root/'runner.py').write_text('changed runner')
        with self.assertRaises(ValueError):self.validate()
        for plan in self.plans.values():plan['implementation_sha256']['runner.py']=queue.digest(self.root/'runner.py')
        (self.root/'library.json').write_text('changed library')
        with self.assertRaises(ValueError):self.validate()


if __name__=='__main__':unittest.main()
