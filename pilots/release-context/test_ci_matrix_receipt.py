import copy
from pathlib import Path
import unittest
from ci_matrix_receipt import review,load


class MatrixReceiptTest(unittest.TestCase):
    def setUp(self):
        self.cases=load(Path(__file__).with_name("ci-matrix-observed.json"))

    def test_actual_public_observations(self):
        result=[review(d["plan"],d["observation"]) for d in self.cases]
        self.assertEqual([(r["matches"],r["passed_jobs"],r["required_jobs"]) for r in result],
                         [(False,5,6),(True,3,3)])
        broken=[j for j in result[0]["jobs"] if j["state"]!="pass"]
        self.assertEqual(broken[0]["conclusion"],"cancelled")
        self.assertEqual(len(broken[0]["missing_steps"]),3)

    def test_green_job_skipped_required_step_is_not_pass(self):
        d=copy.deepcopy(self.cases[1])
        j=next(j for j in d["observation"]["jobs"] if j["name"]=="test (ubuntu-latest, 3.12)")
        s=next(s for s in j["steps"] if s["name"]=="Reproduce combined checkpoint delivery matrix")
        s["conclusion"]="skipped"
        self.assertFalse(review(d["plan"],d["observation"])["matches"])

    def test_omitted_job_fails_duplicate_or_stale_evidence_rejected(self):
        d=copy.deepcopy(self.cases[1]);d["observation"]["jobs"].pop()
        self.assertFalse(review(d["plan"],d["observation"])["matches"])
        for mutation in ("duplicate","run","commit"):
            d=copy.deepcopy(self.cases[1]);o=d["observation"]
            if mutation=="duplicate":o["jobs"].append(o["jobs"][0])
            elif mutation=="run":o["jobs"][0]["run_id"]+=1
            else:o["queried_commit"]="0"*40
            with self.assertRaises(ValueError):review(d["plan"],o)


if __name__=="__main__":
    unittest.main()
