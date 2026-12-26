import unittest
from bytecode_input_replay import replay


class BytecodeInputTests(unittest.TestCase):
    def test_native_import_context_can_hide_same_size_source_change(self):
        r=replay()
        by_mode={row["mode"]:row for row in r["rows"]}
        self.assertEqual(set(by_mode),{"TIMESTAMP","CHECKED_HASH","UNCHECKED_HASH"})
        for row in r["rows"]:
            self.assertEqual(row["original"],"old")
            self.assertNotEqual(row["source_sha256_before"],row["source_sha256_after"])
            self.assertEqual(row["source_bytes"],14)
            self.assertEqual(row["source_mtime_seconds"],1760000000)
            self.assertTrue(row["cache_unchanged"])
            self.assertEqual(row["after_edit_fresh_cache"],"new")
        self.assertEqual([by_mode[m]["after_edit_default"] for m in (
            "TIMESTAMP","CHECKED_HASH","UNCHECKED_HASH")],["old","new","old"])
        self.assertEqual([by_mode[m]["after_edit_always_check_hash"] for m in (
            "TIMESTAMP","CHECKED_HASH","UNCHECKED_HASH")],["old","new","new"])
        self.assertEqual(r["timestamp_changed_mtime_control"],"new")
