"""Figure coverage/publication gates; synthetic temporary rows, no model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import build_calibration_comparison as figure


class CalibrationFigureChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        (self.root/'docs/evaluation').mkdir(parents=True);(self.root/'research').mkdir()
        (self.root/'dist/research').mkdir(parents=True)
        (self.root/'docs/evaluation'/f'{figure.STUDY}.json').write_text('{}')
        self.data={}
        for condition,cohort in figure.COHORTS.items():
            self.data[condition]={'cohort':cohort,'planned_cells':6,'complete':False,'publication_reviewed':False,'running_attempts':[],'attempts':[]}
        self.override=patch.object(figure,'ROOT',self.root);self.override.start()

    def tearDown(self):self.override.stop();self.temp.cleanup()
    def write(self,public=False):
        for condition,cohort in figure.COHORTS.items():
            p=self.root/(f'dist/research/{cohort}.json' if public else f'research/{cohort}-results.json')
            p.write_text(json.dumps(self.data[condition]))
    def row(self,condition,status='submitted',outcome=True):
        return {'task_id':'calibration','model_requested':figure.MODELS[0],'scene_seed':501,
            'agent_method':'codex-session-screen-json-v2' if condition=='direct' else 'codex-session-screen-memory-json-v1',
            'memory_chars':0 if condition=='direct' else 1200,'status':status,'outcome':outcome,
            'requests':20,'submitted_wall_s':10 if status=='submitted' else None}

    def test_unfinished_and_unknown_cells_do_not_become_failed_trials_or_observed_pairs(self):
        self.data['direct']['attempts']=[self.row('direct')]
        self.data['memory']['attempts']=[self.row('memory','infrastructure_error',None)]
        self.write();data=figure.load(preview=True)
        self.assertEqual(data['completed_cells'],2);self.assertFalse(data['complete'])
        empty=next(g for g in data['groups'] if g['model_requested']==figure.MODELS[1])
        self.assertEqual(empty['actual_attempts'],0);self.assertIsNone(empty['success_rate']);self.assertIsNone(empty['wilson95'])
        note=next(g for g in data['groups'] if g['model_requested']==figure.MODELS[0] and g['condition']=='memory')
        self.assertEqual(note['scored'],0);self.assertEqual(note['infrastructure'],1)
        self.assertEqual(data['paired_outcomes'][0]['not_observed_or_infrastructure'],3)

    def test_complete_flags_do_not_substitute_for_exact_cell_coverage(self):
        for condition in self.data:self.data[condition].update(complete=True,publication_reviewed=True)
        self.write(public=True)
        with self.assertRaisesRegex(ValueError,'matrix|matched cells'):figure.load()

    def test_unreviewed_or_running_sources_cannot_write_final_outputs(self):
        self.write(public=True)
        with self.assertRaisesRegex(ValueError,'complete and publication-reviewed'):figure.build()
        self.assertFalse((self.root/'dist/media').exists());self.assertFalse((self.root/'paper').exists())

    def test_duplicate_or_wrong_method_records_cannot_enter_a_figure(self):
        row=self.row('direct');self.data['direct']['attempts']=[row,row];self.write()
        with self.assertRaisesRegex(ValueError,'duplicate'):figure.load(preview=True)
        self.data['direct']['attempts']=[{**row,'memory_chars':1200}];self.write()
        with self.assertRaisesRegex(ValueError,'Condition or memory'):figure.load(preview=True)


if __name__=='__main__':unittest.main()
