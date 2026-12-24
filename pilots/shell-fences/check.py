"""Qualification example: parse declared Markdown shell blocks without running them."""
import argparse
import json
from pathlib import Path
import subprocess

from markdown_it import MarkdownIt


def check(text, expected_blocks):
    blocks = [t for t in MarkdownIt("commonmark").parse(text)
              if t.type == "fence" and t.info.strip() in {"sh", "bash"}]
    if len(blocks) != expected_blocks:
        return {"expected": expected_blocks, "observed": len(blocks),
                "status": "coverage_mismatch", "blocks": []}, 2
    results = []
    for token in blocks:
        lang = token.info.strip()
        cmd = ["/bin/bash", "--noprofile", "--norc", "-n"] if lang == "bash" else ["/bin/sh", "-n"]
        try:
            proc = subprocess.run(cmd, input=token.content.encode("utf-8"),
                                  capture_output=True, timeout=5,
                                  env={"PATH": "/usr/bin:/bin", "LANG": "C"})
            status = "pass" if proc.returncode == 0 else "syntax_rejected"
        except (OSError, subprocess.TimeoutExpired):
            status = "check_unavailable"
        results.append({"fence_line": token.map[0] + 1, "language": lang, "status": status})
    states = {r["status"] for r in results}
    code = 2 if "check_unavailable" in states else 1 if "syntax_rejected" in states else 0
    return {"expected": expected_blocks, "observed": len(blocks),
            "status": ("unavailable" if code == 2 else "rejected" if code else "pass"),
            "blocks": results}, code


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("markdown", type=Path)
    p.add_argument("--expect-blocks", required=True, type=int)
    a = p.parse_args()
    if a.expect_blocks < 1:
        p.error("--expect-blocks must be positive")
    try:
        result, code = check(a.markdown.read_text(encoding="utf-8"), a.expect_blocks)
    except (OSError, UnicodeError):
        p.exit(2, "Cannot read Markdown input.\n")
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
