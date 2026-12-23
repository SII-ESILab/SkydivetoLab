"""Artifact-bound publication reviews; synthetic files, no agent/model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_xrd_resource_comparison import digest,verify_review


class ReviewBoundaryChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.raw={'attempt_id':'synthetic-review-fixture','status':'submitted','record':'record.json'}
        (self.root/'attempt.json').write_text(json.dumps(self.raw))
        (self.root/'screen.mp4').write_bytes(b'not a real video; review gate fixture only')
        (self.root/'record.json').write_text('{}')
        self.review={'attempt_id':self.raw['attempt_id'],'reviewed_by':'synthetic fixture only',
                     'manifest_sha256':digest(self.root/'attempt.json'),'video_sha256':digest(self.root/'screen.mp4'),
                     'record_sha256':digest(self.root/'record.json'),'original_video_ending_reviewed':True,
                     'exported_record_reviewed':True,'ready_interface_reviewed':True}

    def tearDown(self):self.temp.cleanup()

    def save(self):
        (self.root/'resource-review.json').write_text(json.dumps(self.review))

    def test_missing_actual_review_flags_and_stale_terminal_artifacts_block_publication(self):
        for field in ['original_video_ending_reviewed','exported_record_reviewed','ready_interface_reviewed']:
            old=self.review.pop(field);self.save()
            with self.assertRaises(ValueError):verify_review(self.root,self.raw)
            self.review[field]=old
        self.save();self.assertEqual(len(verify_review(self.root,self.raw)),64)
        (self.root/'attempt.json').write_text('changed terminal manifest')
        with self.assertRaises(ValueError):verify_review(self.root,self.raw)

    def test_unsubmitted_outcome_requires_its_trace_review_instead_of_record_flag(self):
        self.raw.update(status='unsubmitted',record=None)
        (self.root/'attempt.json').write_text(json.dumps(self.raw))
        self.review['manifest_sha256']=digest(self.root/'attempt.json');self.save()
        with self.assertRaises(ValueError):verify_review(self.root,self.raw)
        self.review['no_submission_trace_reviewed']=True;self.save()
        self.assertEqual(len(verify_review(self.root,self.raw)),64)


if __name__=='__main__':unittest.main()
