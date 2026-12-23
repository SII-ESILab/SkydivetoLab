"""Offline metadata-boundary tests; no generation, real library or model call."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from sciencecua_cli_library_gate import validate_cli_ledger,TRANSPORT,COMPONENTS
from sciencecua_library import freeze
import test_sciencecua_library as library_fixtures


class CliIntakeChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        hashes={}
        for name in COMPONENTS:
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text('SYNTHETIC UNIT TEST SOURCE; never invoked\n')
            hashes[name]=hashlib.sha256(p.read_bytes()).hexdigest()
        # Modeled metadata only, never written as an experiment manifest or
        # used to make an evaluation-eligible library.
        self.construction={'synthetic_fixture':False,'construction_transport':TRANSPORT,
            'status':'completed','exit_code':0,'model':'unit-test-only','implementation_sha256':hashes,
            'cli_binary_sha256':'a'*64,'inference_semantics':'Unit-test modeled adaptation disclosure',
            'generation_output_cap':None,'dollar_cap':None,'full_method_reproduction':False,
            'execution_guided_evolution':False,'transport_budget':{
                'schema':'skydivetolab.cli-construction-transport.v1','transport':TRANSPORT,
                'synthetic_fixture':False,'model_requested':'unit-test-only','max_requests':2,
                'max_input_bytes':4096,'max_return_chars_after_generation':2048,'max_wall_s':60,
                'request_timeout_s':20,'max_output_tokens':None,'dollar_cap':None,'exact_input_token_cap':None,
                'generation_output_cap':None,'native_cli_tools':False,'function_execution':'upstream application only',
                'buffered_streaming':True,'internal_model_identity_verified':False,'stop_reason':None,
                'request_count_scope':'Forwarded construction HTTP requests / CLI turns; hidden internal CLI transport retries are not enumerated',
                'forwarded_attempts':1,'attempts':[{'attempt':1,'outcome':'succeeded','request_sha256':'b'*64,
                    'response_sha256':'c'*64,'request_bytes':200,'wall_s':1.2,'finish_reason':'tool_calls','usage':None}]}}

    def tearDown(self):self.temp.cleanup()
    def validate(self):return validate_cli_ledger(self.construction,root=self.root)

    def test_missing_usage_stays_unknown_and_limits_remain_transport_specific(self):
        budget=self.validate();self.assertIsNone(budget['max_output_tokens']);self.assertNotIn('max_output_tokens_per_request',budget)
        self.assertIsNone(self.construction['transport_budget']['attempts'][0]['usage'])

    def test_synthetic_stopped_empty_or_unfinished_ledgers_are_ineligible(self):
        original=copy.deepcopy(self.construction)
        changes=[lambda c:c.update(synthetic_fixture=True),
                 lambda c:c['transport_budget'].update(synthetic_fixture=True),
                 lambda c:c['transport_budget'].update(attempts=[],forwarded_attempts=0),
                 lambda c:c['transport_budget'].update(stop_reason='request_budget'),
                 lambda c:c['transport_budget']['attempts'][0].update(outcome='in_flight'),
                 lambda c:c['transport_budget']['attempts'][0].update(synthetic=True)]
        for change in changes:
            self.construction=copy.deepcopy(original);change(self.construction)
            with self.assertRaises(ValueError):self.validate()

    def test_source_drift_and_unbacked_identity_or_cap_claims_are_rejected(self):
        original=copy.deepcopy(self.construction)
        for field,value in [('native_cli_tools',True),('internal_model_identity_verified',True),
                            ('max_output_tokens',2048),('request_timeout_s',None)]:
            self.construction=copy.deepcopy(original);self.construction['transport_budget'][field]=value
            with self.assertRaises(ValueError):self.validate()
        self.construction=copy.deepcopy(original)
        (self.root/COMPONENTS[0]).write_text('changed')
        with self.assertRaisesRegex(ValueError,'source hashes'):self.validate()

    def test_incomplete_hashes_bad_usage_and_old_api_outcomes_are_rejected(self):
        original=copy.deepcopy(self.construction)
        for field,value in [('request_sha256',None),('outcome','completed'),('attempt',2),
                            ('usage',{'total_tokens':0}),('usage',{'prompt_tokens':True}),
                            ('wall_s',float('nan')),('request_bytes',4097)]:
            self.construction=copy.deepcopy(original);self.construction['transport_budget']['attempts'][0][field]=value
            with self.assertRaises(ValueError):self.validate()

    def test_real_library_intake_requires_explicit_transport_and_rejects_fixtures(self):
        fixture=library_fixtures.LibraryChecks(methodName='runTest');fixture.setUp()
        try:
            construction=json.loads(fixture.construction.read_text());construction['construction_transport']=TRANSPORT
            fixture.write(fixture.construction,construction)
            with self.assertRaisesRegex(ValueError,'explicit construction transport'):
                freeze(fixture.construction,fixture.result,fixture.export,fixture.review,fixture=True)
            with self.assertRaisesRegex(ValueError,'Synthetic CLI libraries'):
                freeze(fixture.construction,fixture.result,fixture.export,fixture.review,
                       fixture=True,construction_transport=TRANSPORT)
        finally:fixture.tearDown()


if __name__=='__main__':unittest.main()
