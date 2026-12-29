"""Replay protected-path policy from independently pinned public Git tree metadata.

Supply complete recursive GitHub tree inventories, named by their exact SHA.
This creates only disposable Git tree objects, never downloads blob contents.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from protected_tree_receipt import review, PIN


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON member")
        result[key] = value
    return result


def reconstruct(repo, inventory, pin, cache):
    if not PIN.fullmatch(pin) or len(pin) != 40:
        raise ValueError("expected Git SHA-1 tree pin")
    if inventory.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("inventory budget")
    doc = json.loads(inventory.read_bytes(), object_pairs_hook=unique)
    if doc.get("truncated") is not False:
        raise ValueError("incomplete inventory")
    groups, declared, seen = defaultdict(list), {}, set()
    for row in doc["tree"]:
        path, mode, kind, sha = (row[k] for k in ("path", "mode", "type", "sha"))
        parts = path.split("/")
        if (not parts or any(not p or p in (".", "..") or "\0" in p for p in parts)
                or path in seen or not PIN.fullmatch(sha) or len(sha) != 40
                or (mode, kind) not in (("040000", "tree"), ("100644", "blob"),
                    ("100755", "blob"), ("120000", "blob"), ("160000", "commit"))):
            raise ValueError("invalid inventory entry")
        seen.add(path)
        parent = "/".join(parts[:-1])
        groups[parent].append((parts[-1], mode, kind, sha))
        if kind == "tree":
            declared[path] = sha
    if set(groups) - {""} != set(declared) or len(seen) > 100_000:
        raise ValueError("missing subtree inventory or budget")
    result = {}
    for parent in sorted(groups, key=lambda p: p.count("/") + bool(p), reverse=True):
        oid = declared[parent] if parent else pin
        lines = b"".join(
            f"{mode} {kind} {sha}\t{name}\0".encode("utf-8")
            for name, mode, kind, sha in groups[parent]
        )
        # A repeated tree can be reused only after independently checking its
        # actual child entries; Git canonicalizes entry ordering.
        signature = tuple(sorted(groups[parent]))
        if cache.get(oid) != signature:
            run = subprocess.run(["git", "-C", str(repo), "mktree", "-z", "--missing"],
                                 input=lines, capture_output=True, timeout=30)
            if run.returncode or run.stdout.strip().decode("ascii") != oid:
                raise ValueError("tree object does not match independent pin")
            cache[oid] = signature
        result[parent] = oid
    if result.get("") != pin:
        raise ValueError("root tree pin mismatch")
    return pin


def replay(folder):
    base = "4a7f3a5de576336388ad9c99ad342f4732a10c93"
    pairs = [
        (2065, "79a39fbd2b901e9c99910019889afe682ab6834d", "cb44ef42a4fe9832da6911633517a5b0ac55092c"),
        (2066, "6a3e83ae6049472d2f7f310408332d54d19bd170", "5705e011207397c44ca3a11114f67f921fdeab94"),
        (2067, "cc167625fad31803392e526768f8a09277efb1b5", "3d53831fe8b43054a8baae61347d18d44ca3e862"),
    ]
    with TemporaryDirectory(prefix="protected-tree-") as temp:
        repo = Path(temp)
        subprocess.run(["git", "-C", temp, "init", "-q", "--object-format=sha1"], check=True, capture_output=True)
        cache = {}
        for pin in [base] + [pin for _, old, new in pairs for pin in (old, new)]:
            reconstruct(repo, folder / (pin + ".json"), pin, cache)
        cases = []
        for pr, old, new in pairs:
            before = review(repo, base, old, ["AGENTS.md"])
            after = review(repo, base, new, ["AGENTS.md"])
            if before["matches"] or not after["matches"] or len(before["changes"]) != 1:
                raise ValueError("unexpected public tree replay")
            cases.append({"pr": pr, "previous": before, "corrected": after})
        return {"base_tree": base, "cases": cases, "trees_verified": 7,
                "blob_content_downloaded": False, "git_worktree_checkout": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventories", type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(replay(args.inventories), sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        p.exit(2, "public tree replay unavailable: " + type(exc).__name__ + "\n")
