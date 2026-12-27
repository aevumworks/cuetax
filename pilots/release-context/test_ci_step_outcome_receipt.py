import copy
from pathlib import Path
import subprocess
import sys
import unittest

from ci_matrix_receipt import load, review as matrix_review
from ci_step_outcome_receipt import review


class RawOutcomeTests(unittest.TestCase):
    def setUp(self):
        self.data = load(Path(__file__).with_name("ci-step-outcome-observed.json"))

    def test_actual_service_status_and_logged_outcome_diverge(self):
        plan, obs = self.data["plan"], self.data["observation"]
        self.assertTrue(matrix_review(plan, obs)["matches"])
        result = review(plan, obs)
        self.assertEqual((result["effective_matrix_matches"],result["matches"],
                          result["passing_outcomes"]), (True, False, 1))
        self.assertEqual([(r["outcome"],r["conclusion"]) for r in result["outcomes"]],
                         [("success","success"),("failure","success")])
        cli = Path(__file__).with_name("ci_step_outcome_receipt.py")
        proc = subprocess.run([sys.executable,"-S","-B",str(cli),
                               str(Path(__file__).with_name("ci-step-outcome-observed.json"))],
                              capture_output=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)

    def test_missing_is_not_success_and_synthetic_all_success_control(self):
        d = copy.deepcopy(self.data)
        d["observation"]["step_outcomes"].pop()
        r = review(d["plan"],d["observation"])
        self.assertFalse(r["matches"])
        self.assertEqual(r["outcomes"][1]["status"], "missing")
        d = copy.deepcopy(self.data)
        for item in d["observation"]["step_outcomes"]:
            item["outcome"] = "success"
        self.assertTrue(review(d["plan"],d["observation"])["matches"])

    def test_bad_identity_duplicate_or_conclusion_rejected(self):
        for key,value in (("job_id",0),("run_id",0),("attempt",2),("head_sha","0"*40),
                          ("step","other"),("conclusion","failure"),("outcome","invented")):
            d=copy.deepcopy(self.data);d["observation"]["step_outcomes"][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                review(d["plan"],d["observation"])
        d=copy.deepcopy(self.data)
        d["observation"]["step_outcomes"].append(d["observation"]["step_outcomes"][0])
        with self.assertRaises(ValueError):
            review(d["plan"],d["observation"])


if __name__ == "__main__":
    unittest.main()
