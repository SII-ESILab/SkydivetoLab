"""Independent retained normal-UI controls and explicit bad/missing state checks."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from xrd_save_state import save_state


class XrdSaveStateChecks(unittest.TestCase):
    def controls(self):
        control=json.loads((ROOT/'dist/research/xrd-s4-controls-20261219.json').read_text())
        return [json.loads((ROOT/'dist'/c['record_url']).read_text()) for c in control['controls']]

    def test_all_three_retained_normal_ui_controls_have_consistent_save_state(self):
        records=self.controls()
        self.assertEqual([r['evaluation']['success'] for r in records],[True,False,True])
        self.assertEqual([save_state(r)['consistent_save_state'] for r in records],[True,True,True])

    def test_known_bad_state_is_false_without_modifying_the_original_score(self):
        record=self.controls()[0];original=copy.deepcopy(record)
        last=[s for s in record['upstream']['steps'] if s['subtask_id']=='S8'][-1]
        last['state_snapshot']['power_ready']=False
        self.assertFalse(save_state(record)['consistent_save_state'])
        self.assertTrue(record['evaluation']['success'])
        self.assertTrue(original['upstream']['steps'][-1]['state_snapshot']['power_ready'])

    def test_upstream_first_specimen_flag_does_not_override_power_configuration_proxy(self):
        record=self.controls()[0]
        [s for s in record['upstream']['steps'] if s['subtask_id']=='S8'][-1]['state_snapshot']['specimen_selected']=False
        result=save_state(record)
        self.assertTrue(result['consistent_save_state'])
        self.assertIs(result['snapshot']['specimen_selected'],False)
        self.assertIn('excluded',result['specimen_flag_limit'])

    def test_missing_or_invalid_state_remains_unknown(self):
        self.assertIsNone(save_state(None)['consistent_save_state'])
        for invalid in [None,True,float('nan')]:
            record=self.controls()[0]
            [s for s in record['upstream']['steps'] if s['subtask_id']=='S8'][-1]['state_snapshot']['step_val']=invalid
            self.assertIsNone(save_state(record)['consistent_save_state'])

    def test_absent_save_event_is_false_and_different_task_is_rejected(self):
        record=self.controls()[0]
        record['upstream']['steps']=[s for s in record['upstream']['steps'] if s['subtask_id']!='S8']
        self.assertFalse(save_state(record)['consistent_save_state'])
        record['task_id']='xrd-prepare'
        with self.assertRaises(ValueError):save_state(record)


if __name__=='__main__':unittest.main()
