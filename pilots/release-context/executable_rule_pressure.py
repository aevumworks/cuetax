"""Isolated mutation qualification of one pinned BatchReceipt acceptance rule."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

BASE = "144f0ef3c590e4542e371037becfcc905028cedf"
EXPANDED = "0f4101d5ee210b260faad755a2e95026675d9c55"
GATE = 'and not inventory["unsupported_entries"]'


def replay(checkout):
    checkout = Path(checkout).resolve()
    # Use only the pinned, trusted commits from this open-source project.
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], timeout=30)
    for commit in (BASE, EXPANDED):
        if git("rev-parse", commit).decode().strip() != commit:
            raise ValueError("pinned commit unavailable")
    baseline_zip = git("archive", "--format=zip", BASE)
    improved_tests = git("show", EXPANDED + ":test_exact_stage.py")
    case_results = []
    # Keep source and test changes orthogonal; copy only the expanded test
    # file from the later commit, not its package version or implementation.
    for expanded in (False, True):
        for mutated in (False, True):
            with tempfile.TemporaryDirectory(prefix="cuetax-rule-pressure-") as td:
                root = Path(td)
                with zipfile.ZipFile(io.BytesIO(baseline_zip)) as archive:
                    archive.extractall(root)
                if expanded:
                    (root/"test_exact_stage.py").write_bytes(improved_tests)
                if mutated:
                    source = root/"batchreceipt.py"
                    text = source.read_text(encoding="utf-8")
                    if text.count(GATE) != 1:
                        raise ValueError("gate anchor differs from pinned fixture")
                    source.write_text(text.replace(GATE, "and True"), encoding="utf-8")
                proc = subprocess.run([sys.executable, "-B", "-m", "unittest", "-v"],
                                      cwd=root, capture_output=True, text=True, timeout=120,
                                      env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
                summary = re.search(r"^Ran (\d+) tests? in ", proc.stderr, re.M)
                names = re.findall(r"^FAIL: (\S+)", proc.stderr, re.M)
                if not summary or "skipped" in proc.stderr:
                    raise RuntimeError("missing/partially skipped native test evidence")
                observed = {"expanded":expanded,"mutated":mutated,
                            "exit":proc.returncode,"tests":int(summary.group(1)),
                            "failed_tests":names}
                expected_names = sorted([
                    "test_extra_fifo_is_not_opened_or_accepted",
                    "test_extra_link_alone_fails_despite_complete_expected_inventory",
                ]) if expanded and mutated else []
                if (observed["tests"] != (52 if expanded else 50) or
                        observed["exit"] != int(expanded and mutated) or
                        sorted(names) != expected_names):
                    raise RuntimeError(f"unexpected replay result: {observed}")
                case_results.append(observed)
    return {"base":BASE,"test_source":EXPANDED,"cases":case_results,
            "scope":"one selected hypothetical mutant, no model calls"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("batchreceipt_checkout",type=Path)
    args=p.parse_args()
    try:
        result=replay(args.batchreceipt_checkout)
    except (ValueError,OSError,subprocess.SubprocessError,RuntimeError) as exc:
        p.exit(2,f"Cannot reproduce on this host: {exc}\n")
    print(json.dumps(result,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
