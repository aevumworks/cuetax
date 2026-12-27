import copy
from pathlib import Path
import unittest

from ci_matrix_receipt import review,load


class AttemptReceiptTests(unittest.TestCase):
    def setUp(self):
        self.cases=load(Path(__file__).with_name("ci-attempt-observed.json"))
    def test_actual_attempts_same_run_different_effective_result(self):
        a,b=self.cases
        x,y=(review(c["plan"],c["observation"]) for c in (a,b))
        self.assertEqual((x["passed_jobs"],x["matches"]),(4,False))
        self.assertEqual((y["passed_jobs"],y["matches"]),(6,True))
        self.assertEqual((y["within_attempt_passed_jobs"],y["carried_passed_jobs"],y["unknown_timing_passed_jobs"]),(2,4,0))
        strict=review(dict(b["plan"],require_fresh=True),b["observation"])
        self.assertTrue(strict["effective_matches"])
        self.assertFalse(strict["matches"])
        self.assertTrue(set(j["id"] for j in a["observation"]["jobs"]).isdisjoint(j["id"] for j in b["observation"]["jobs"]))
        with self.assertRaises(ValueError):review(b["plan"],a["observation"])
    def test_unknown_timing_and_mixed_attempts_refused(self):
        base=self.cases[1]
        for field,value in (("run_attempt",1),("head_sha","0"*40)):
            d=copy.deepcopy(base);d["observation"]["jobs"][0][field]=value
            with self.assertRaises(ValueError):review(d["plan"],d["observation"])
        d=copy.deepcopy(base);d["observation"]["jobs"][0].pop("completed_at")
        self.assertEqual(review(d["plan"],d["observation"])["unknown_timing_passed_jobs"],1)
        with self.assertRaises(ValueError):review(dict(d["plan"],require_fresh=True),d["observation"])
        with self.assertRaises(ValueError):review(dict(base["plan"],attempt=True),base["observation"])
    def test_legacy_run_level_behavior_still_explicit(self):
        d=copy.deepcopy(self.cases[1]);d["plan"].pop("attempt")
        r=review(d["plan"],d["observation"])
        self.assertTrue(r["matches"]);self.assertNotIn("attempt",r)
        with self.assertRaises(ValueError):review(dict(d["plan"],require_fresh=True),d["observation"])
