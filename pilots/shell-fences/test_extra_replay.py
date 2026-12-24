import os
import shutil
import unittest

from extra_replay import replay


@unittest.skipUnless(all(shutil.which(s, path=os.defpath) for s in ("bash", "zsh")),
                     "requires Bash and Zsh")
class ExtraReplayTests(unittest.TestCase):
    def test_syntax_pass_does_not_imply_exact_argument(self):
        rows = replay()
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(r["syntax_exit"] == 0 for r in rows))
        by_key = {(r["shell"], r["matching_filename"], r["spelling"]): r
                  for r in rows}
        self.assertTrue(all(r["exact"] for r in rows if r["spelling"] == "quoted"))
        self.assertTrue(by_key["bash", False, "bare"]["exact"])
        self.assertNotEqual(by_key["zsh", False, "bare"]["stub_exit"], 0)
        for shell in ("bash", "zsh"):
            row = by_key[shell, True, "bare"]
            self.assertEqual(row["stub_exit"], 0)
            self.assertEqual(row["argv"], ["install", "openaia"])
            self.assertFalse(row["exact"])
