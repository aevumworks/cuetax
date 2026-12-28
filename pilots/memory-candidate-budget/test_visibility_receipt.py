import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from visibility_receipt import SCHEMA, review


def capture(kind, rows):
    return {"schema": SCHEMA, "checkpoint_id": "trial", "kind": kind,
            "complete": True, "sections": [{"heading": h, "lines": lines} for h, lines in rows]}


def edits(*targets):
    return {"schema": SCHEMA, "checkpoint_id": "trial",
            "edits": [{"op": op, "heading": h, "content": ""} for op, h in targets]}


class TestVisibility(unittest.TestCase):
    def setUp(self):
        self.a = ("旧", ["## 旧", "", "保留数据", ""])
        self.b = ("New", ["## New", "complete", ""])
        self.prior = capture("prior", [self.a, self.b])

    def test_exact_omitted_partial(self):
        for shown, reason in (([self.a], "complete_unique_visibility"), ([], "not_visible"),
                               ([("旧", ["## 旧", ""])], "not_exactly_visible")):
            r = review(self.prior, capture("visible", shown), edits(("replace", "旧")))
            self.assertEqual(r["edits"][0]["observed_condition"], reason)
            self.assertEqual(r["matches"], reason == "complete_unique_visibility")

    def test_duplicate_and_unused(self):
        prior = capture("prior", [self.a, self.a, self.b])
        report = review(prior, capture("visible", [self.a, self.b]),
                        edits(("delete", "旧"), ("replace", "New"), ("add", "Future")))
        self.assertEqual([r["qualified"] for r in report["edits"]], [False, True, True])
        self.assertEqual(report["refused_edits"], 1)
        self.assertFalse(review(prior, capture("visible", [self.b]), edits(("add", "旧")))["matches"])

    def test_missing_and_multiple_targets(self):
        r = review(self.prior, capture("visible", [self.b]), edits(("replace", "Unknown")))
        self.assertEqual(r["edits"][0]["observed_condition"], "missing_prior")
        with self.assertRaises(ValueError):
            review(self.prior, capture("visible", [self.b]), edits(("replace", "New"), ("delete", "New")))

    def test_malformed_association(self):
        a = capture("visible", [self.b])
        a["checkpoint_id"] = "other"
        with self.assertRaises(ValueError):
            review(self.prior, a, edits(("replace", "New")))
        with self.assertRaises(ValueError):
            review(self.prior, capture("visible", [self.b]), edits(("replace", "## New")))
        with self.assertRaises(ValueError):
            review(self.prior, capture("visible", [("unexpected", ["## unexpected"])]), edits(("add", "Future")))

    def test_native_cli_and_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / (n+".json") for n in ("prior", "visible", "edits")]
            objects = [self.prior, capture("visible", [self.b]), edits(("delete", "旧"))]
            raws = []
            for p, obj in zip(paths, objects):
                raw = json.dumps(obj).encode()
                p.write_bytes(raw)
                raws.append(raw)
            pin = [hashlib.sha256(raw).hexdigest() for raw in raws]
            cmd = [sys.executable, "-S", "-B", str(Path(__file__).with_name("visibility_receipt.py")),
                   *map(str,paths), "--require-prior-sha256", pin[0], "--require-visible-sha256"]
            q = subprocess.run(cmd + [pin[1]], capture_output=True)
            self.assertEqual(q.returncode, 1)
            self.assertEqual(json.loads(q.stdout)["edits_sha256"], pin[2])
            self.assertEqual(subprocess.run(cmd + ["0"*64], capture_output=True).returncode, 2)
            self.assertEqual([p.read_bytes() for p in paths], raws)


if __name__ == "__main__":
    unittest.main()
