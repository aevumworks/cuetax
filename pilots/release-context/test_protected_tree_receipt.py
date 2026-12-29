import subprocess
import tempfile
import unittest
from pathlib import Path

from protected_tree_receipt import review
from protected_public_tree_replay import reconstruct
import json


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args],
                                   stderr=subprocess.DEVNULL).decode().strip()


class ProtectedTreeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")
        self.write("nested/AGENTS.md", b"original\n")
        self.write("code.py", b"old\n")
        self.first = self.snapshot()

    def write(self, relative, data):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def snapshot(self):
        git(self.root, "add", "-A")
        return git(self.root, "write-tree")

    def compare(self, pin):
        return review(self.root, self.first, pin, ["AGENTS.md"])

    def test_unchanged_policy_file_ignores_unstaged_changes(self):
        self.write("code.py", b"new\n")
        second = self.snapshot()
        self.write("nested/AGENTS.md", b"not staged\n")
        self.assertTrue(self.compare(second)["matches"])
        self.assertEqual(self.compare(second)["before_protected"], 1)
        self.assertFalse(self.compare(self.snapshot())["matches"])

    def test_rename_and_case_sensitive_path_identity(self):
        old = self.root / "nested/AGENTS.md"
        old.rename(old.with_name("agent-rules.md"))
        self.write("elsewhere/agents.md", b"original\n")
        self.assertEqual(self.compare(self.snapshot())["changes"], [
            {"path": "elsewhere/agents.md", "status": "added"},
            {"path": "nested/AGENTS.md", "status": "removed"},
        ])

    def test_mode_change_same_blob(self):
        git(self.root, "update-index", "--chmod=+x", "nested/AGENTS.md")
        self.assertEqual(self.compare(git(self.root, "write-tree"))["changes"],
                         [{"path": "nested/AGENTS.md", "status": "changed"}])

    def test_protected_directory_and_special_path(self):
        self.write("a space/AGENTS.md/规则.txt", b"new")
        self.assertEqual(self.compare(self.snapshot())["changes"],
                         [{"path": "a space/AGENTS.md/规则.txt", "status": "added"}])

    def test_reconstruct_metadata_and_reject_changed_blob_declaration(self):
        raw = subprocess.check_output(["git", "-C", str(self.root), "ls-tree",
                                       "-r", "-t", "-z", self.first])
        rows = []
        for record in raw.split(b"\0")[:-1]:
            header, name = record.split(b"\t", 1)
            mode, kind, sha = header.decode("ascii").split()
            rows.append({"path": name.decode("utf-8"), "mode": mode, "type": kind, "sha": sha})
        with tempfile.TemporaryDirectory() as d:
            target = Path(d)
            git(target, "init", "-q", "--object-format=sha1")
            inventory = target / "inventory.json"
            inventory.write_text(json.dumps({"truncated": False, "tree": rows}))
            self.assertEqual(reconstruct(target, inventory, self.first, {}), self.first)
            self.assertTrue(review(target, self.first, self.first, ["AGENTS.md"])["matches"])
            for row in rows:
                if row["type"] == "blob":
                    row["sha"] = "f" * 40
                    break
            inventory.write_text(json.dumps({"truncated": False, "tree": rows}))
            with self.assertRaises(ValueError):
                reconstruct(target, inventory, self.first, {})

    def test_invalid_rules_and_mutable_refs(self):
        for names in ([], ["a/b"], ["AGENTS.md", "agents.md"], [".."]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                review(self.root, self.first, self.first, names)
        with self.assertRaises(ValueError):
            self.compare("HEAD")
        with self.assertRaises(ValueError):
            self.compare("0" * 40)


if __name__ == "__main__":
    unittest.main()
