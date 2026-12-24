import json
from pathlib import Path
import unittest

from mixed_resilience import analyze, catalog
from score import evaluate
from extend_suite import Q


class MixedResilienceTests(unittest.TestCase):
    def test_catalog_extension_and_every_single_omission(self):
        report = analyze()
        self.assertEqual(report, json.loads(Path(__file__).with_name("mixed-resilience-observed.json").read_text()))
        self.assertEqual(report["semantic_classes"], 72)
        self.assertEqual(report["starting_pairs_at_distance_one"], 24)
        self.assertTrue(report["one_test_pairs_differ_only_in_precedence"])
        self.assertFalse(report["one_new_distinct_column_suffices"])
        self.assertEqual(report["minimum_extension_size_in_catalog"], 2)
        policies, _, columns = catalog()
        extended = columns + [
            tuple(evaluate(p, Q, case) for p in policies) for case in report["selected_two_row_cases"]]
        self.assertEqual(len(set(extended)), 155)
        signatures = list(zip(*extended))
        for omitted in range(len(extended)):
            self.assertEqual(len({s[:omitted] + s[omitted+1:] for s in signatures}), 72)
