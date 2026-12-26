import unittest
from blind_diff_replay import replay,attribute_replay


class BlindDiffTest(unittest.TestCase):
    def test_scoring_diffs_are_condition_relative_and_scope_checked(self):
        r=replay();rows=r['rows']
        self.assertEqual([x['common_diff_paths'] for x in rows],[['app.py'],['app.py','guide.md'],['app.py','guide.md']])
        self.assertEqual([x['common_diff_has_treatment_text'] for x in rows],[False,True,True])
        self.assertEqual([x['relative_diff_paths'] for x in rows],[['app.py']]*3)
        self.assertTrue(all(not x['relative_diff_has_treatment_text'] and x['commit_message_has_arm'] for x in rows))
        self.assertTrue(r['identical_relative_diffs'] and r['scope_violation_refused'] and r['different_code_diff_distinguished'])


    def test_worktree_binary_attribute_cannot_collapse_scored_text_changes(self):
        self.assertTrue(all(attribute_replay().values()))
