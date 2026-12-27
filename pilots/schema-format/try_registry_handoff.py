"""Try independently pinned schema composition and actual receiver handoff offline."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parent
ID = "https://fixture.invalid/id"
AMOUNT = "https://fixture.invalid/amount"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def run():
    # Synthetic source artifacts stand in for individually reviewed packages.
    root = b'{"type":"object","properties":{"id":{"$ref":"https://fixture.invalid/id"},"amount":{"$ref":"https://fixture.invalid/amount"}},"required":["id","amount"],"additionalProperties":false}'
    approved_id = b'{"https://fixture.invalid/id":{"type":"integer"}}'
    approved_amount = b'{"https://fixture.invalid/amount":{"type":"number"}}'
    conflicting_id = b'{"https://fixture.invalid/id":{"type":"string"}}'
    approved = {ID: sha(approved_id), AMOUNT: sha(approved_amount)}
    root_pin = sha(root)
    with TemporaryDirectory() as tmp:
        p = Path(tmp)
        def write(name, data):
            path = p / name
            path.write_bytes(data)
            return path
        root_path = write("root.json", root)
        ids = write("ids.json", approved_id)
        amounts = write("amounts.json", approved_amount)
        conflict = write("conflicting-ids.json", conflicting_id)
        combined = p / "registry.json"

        def cli(script, *args):
            q = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *map(str, args)],
                               capture_output=True, timeout=20)
            return q.returncode, json.loads(q.stdout) if q.stdout else None

        def compose(parts, pins, out):
            args = []
            for part, pin in zip(parts, pins):
                args.extend(["--part", part, "--require-part-sha256", pin])
            return cli("registry_compose.py", *args, "--out", out)

        code, receipt = compose([ids, amounts], [approved[ID], approved[AMOUNT]], combined)
        assert code == 0 and receipt["output_created"]
        registry_bytes = combined.read_bytes()
        registry_pin = receipt["registry_sha256"]
        assert registry_pin == sha(registry_bytes)
        second = p / "reordered.json"
        assert compose([amounts, ids], [approved[AMOUNT], approved[ID]], second)[0] == 0
        assert second.read_bytes() == registry_bytes
        rejected = p / "conflict.json"
        conflict_exit, _ = compose([ids, conflict], [approved[ID], sha(conflicting_id)], rejected)
        assert conflict_exit == 1 and not rejected.exists()
        wrong_pin_exit, _ = compose([conflict, amounts], [approved[ID], approved[AMOUNT]], p / "wrong.json")
        assert wrong_pin_exit == 2 and not (p / "wrong.json").exists()
        existing_exit, _ = compose([ids, amounts], [approved[ID], approved[AMOUNT]], combined)
        assert existing_exit == 2 and combined.read_bytes() == registry_bytes

        cases = []
        for label, original, expected, changes in [
            ("exact", b'{"id":42,"amount":1.125}', 0, 0),
            ("rounded", b'{"id":9007199254740993,"amount":0.10000000000000001}', 1, 2),
        ]:
            raw = write(label + "-raw.json", original)
            observed = subprocess.run(
                ["node", "-e", "const s=require('fs').readFileSync(0,'utf8');process.stdout.write(JSON.stringify(JSON.parse(s)))"],
                input=original, capture_output=True, check=True, timeout=15).stdout
            parsed = write(label + "-parsed.json", observed)
            args = [root_path, combined, raw, "--require-root-sha256", root_pin,
                    "--require-registry-sha256", registry_pin]
            plain, _ = cli("registry_receipt.py", *args)
            exit_code, review = cli("registry_receipt.py", *args, "--parsed", parsed)
            assert plain == 0 and review["arguments_valid"] and review["parsed_valid"]
            assert exit_code == expected and review["differences"]["changed"] == changes
            assert not review["dispatch_authorized"]
            cases.append({"case": label, "raw_only_exit": plain, "receiver_exit": exit_code,
                          "changed_values": changes})
        assert ids.read_bytes() == approved_id and amounts.read_bytes() == approved_amount
        assert root_path.read_bytes() == root and combined.read_bytes() == registry_bytes
        return {"cases": cases, "composition_conflict_exit": conflict_exit,
                "wrong_source_pin_exit": wrong_pin_exit, "existing_destination_exit": existing_exit,
                "order_invariant": True, "originals_preserved": True,
                "dispatch_authorized": False, "network_requests": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    options = parser.parse_args()
    result = run()
    if options.json:
        print(json.dumps(result, sort_keys=True))
    else:
        for case in result["cases"]:
            print(f"{case['case']}: schema-only={case['raw_only_exit']}, exact handoff={case['receiver_exit']}, changed={case['changed_values']}")
        print("Conflicting packages, incorrect pins and overwrite refused. No tool was dispatched.")
