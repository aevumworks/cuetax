"""One-command offline context chain trial (no SDK or network)."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def encoded(value):
    return json.dumps(value, ensure_ascii=False).encode("utf8")


def pin(value):
    return hashlib.sha256(value).hexdigest()


def turn(role, text):
    return {"role": role, "parts": [{"text": text}]}


def run():
    # Fictional text is deliberately long enough to make the witness useful.
    base = [turn("user", "approved fictional context 图😀 " * 1000),
            turn("model", "first answer"), turn("user", "continue")]
    tail1 = [turn("model", "first fictional tool call"), turn("user", "first result")]
    tail2 = [turn("model", "second fictional tool call"), turn("user", "second result")]
    approval = {"steps": [{"id": "initial", "append": base},
                          {"id": "round1", "append": tail1},
                          {"id": "round2", "append": tail2}]}
    expected = {"initial": {"contents": base}, "round1": {"contents": base + tail1},
                "round2": {"contents": base + tail1 + tail2}}
    wrong = [base[1], {"role": "user", "parts": base[0]["parts"] + base[2]["parts"]}]
    bad_last = {**expected, "round2": {"contents": wrong + tail1 + tail2}}
    bad_both = {**bad_last, "round1": {"contents": wrong + tail1}}

    with TemporaryDirectory(prefix="cuetax-context-trial-") as tmp:
        root = Path(tmp)
        a, m, o = [root / name for name in ("approved.json", "witness.json", "requests.json")]
        approval_bytes = encoded(approval)
        a.write_bytes(approval_bytes)

        def cli(mode, arguments, expected_exit):
            proc = subprocess.run([sys.executable, "-S", "-B", str(ROOT / "chain_receipt.py"),
                                   mode, *map(str, arguments)], capture_output=True, timeout=15)
            if proc.returncode != expected_exit:
                raise RuntimeError(f"expected exit {expected_exit}, got {proc.returncode}: {proc.stderr!r}")
            return json.loads(proc.stdout) if proc.stdout else None

        captured = cli("capture", [a, "--require-approved-sha256", pin(approval_bytes), "--out", m], 0)
        witness = m.read_bytes()
        if captured["contract_sha256"] != pin(witness):
            raise RuntimeError("witness pin mismatch")
        a.rename(root / "archived-original.json")
        if a.exists():
            raise RuntimeError("original still on review path")
        results = []
        for name, observations, status, first, differs, missing in [
            ("complete", expected, 0, None, [], []),
            ("late-drift", bad_last, 1, "round2", ["round2"], []),
            ("persistent-drift", bad_both, 1, "round1", ["round1", "round2"], []),
            ("missing-middle-with-drift", {k: v for k, v in bad_last.items() if k != "round1"},
             2, "round1", ["round2"], ["round1"]),
            ("missing-middle-without-drift", {k: v for k, v in expected.items() if k != "round1"},
             2, "round1", [], ["round1"]),
        ]:
            o.write_bytes(encoded({"requests": observations}))
            result = cli("verify", [m, o, "--require-contract-sha256", pin(witness)], status)
            if (result["first_nonmatching_step"] != first or
                    result["step_ids_by_status"]["differs"] != differs or
                    result["step_ids_by_status"]["unverified"] != missing):
                raise RuntimeError("unexpected step classification")
            results.append({"case": name, "exit": status, "first_nonmatching_step": first,
                            "step_ids_by_status": result["step_ids_by_status"]})
        # Verify malformed pin is unavailable, not a passing receipt.
        if cli("verify", [m, o, "--require-contract-sha256", "0" * 64], 2) is not None:
            raise RuntimeError("unexpected report on malformed pin")
        if (root / "archived-original.json").read_bytes() != approval_bytes or m.read_bytes() != witness:
            raise RuntimeError("approval bytes changed")
        return {"fictional": True, "live_requests": 0, "approved_bytes": len(approval_bytes),
                "witness_bytes": len(witness), "cases": results,
                "wrong_pin_refused": True, "original_archived": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    options = parser.parse_args()
    result = run()
    if options.json:
        print(json.dumps(result, sort_keys=True, indent=2))
    else:
        print("Fictional context only; no SDK, network or tool execution.")
        print(f"Approved {result['approved_bytes']} bytes; digest witness {result['witness_bytes']} bytes.")
        for row in result["cases"]:
            print(f"{row['case']}: exit {row['exit']}; first nonmatch {row['first_nonmatching_step']}; "
                  f"differs {row['step_ids_by_status']['differs']}; "
                  f"unverified {row['step_ids_by_status']['unverified']}")
        print("All five scenarios and the invalid-pin control matched expected outcomes.")
