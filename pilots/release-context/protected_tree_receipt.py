"""Read-only Git snapshot policy: keep explicitly protected paths unchanged."""
import argparse
import json
import re
import subprocess
from pathlib import Path

PIN = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, check=False, timeout=30,
    )
    if result.returncode:
        raise ValueError("Git snapshot unavailable")
    return result.stdout


def protected_inventory(root, pin, names):
    if not isinstance(pin, str) or not PIN.fullmatch(pin):
        raise ValueError("require full immutable tree or commit object ID")
    kind = git(root, "cat-file", "-t", pin).strip()
    if kind not in (b"tree", b"commit"):
        raise ValueError("expected a Git tree or commit")
    tree = git(root, "rev-parse", pin + "^{tree}").strip().decode("ascii")
    raw = git(root, "ls-tree", "-r", "-z", "--full-tree", tree)
    if len(raw) > 64 * 1024 * 1024 or (raw and not raw.endswith(b"\0")):
        raise ValueError("unsupported tree inventory")
    records = {}
    for record in raw.split(b"\0")[:-1]:
        header, path = record.split(b"\t", 1)
        mode, typ, oid = header.decode("ascii").split()
        if not PIN.fullmatch(oid):
            raise ValueError("invalid Git object ID")
        name = path.decode("utf-8", errors="strict")
        components = name.split("/")
        if any(component.casefold() in names for component in components):
            if name in records:
                raise ValueError("duplicate protected path")
            records[name] = (mode, typ, oid)
    return tree, records


def review(root, before, after, basenames):
    if (not basenames or len(basenames) > 32 or
            any(not isinstance(n, str) or not n or n in (".", "..")
                or any(c in n for c in "/\\\0") for n in basenames)):
        raise ValueError("require explicit protected basenames")
    names = {n.casefold() for n in basenames}
    if len(names) != len(basenames):
        raise ValueError("duplicate case-insensitive protected basenames")
    a_tree, a = protected_inventory(root, before, names)
    b_tree, b = protected_inventory(root, after, names)
    changed = [{"path": p, "status": "added" if p not in a else
                "removed" if p not in b else "changed"}
               for p in sorted(a.keys() | b.keys()) if a.get(p) != b.get(p)]
    return {"scope": "explicit_casefolded_basenames_in_git_tree",
            "before_tree": a_tree, "after_tree": b_tree,
            "before_protected": len(a), "after_protected": len(b),
            "matches": not changed, "changes": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--basename", action="append", required=True)
    args = parser.parse_args()
    try:
        result = review(args.repository, args.before, args.after, args.basename)
    except (ValueError, OSError, UnicodeError, subprocess.TimeoutExpired):
        parser.exit(2, "protected tree comparison unavailable\n")
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return int(not result["matches"])


if __name__ == "__main__":
    raise SystemExit(main())
