"""Prove both pinned-schema validation and local parsed-value fidelity are necessary."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
URI = "https://fixture.invalid/payload"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def replay():
    root = json.dumps({"type": "object", "properties": {"payload": {"$ref": URI}},
                       "required": ["payload"], "additionalProperties": False}).encode()
    registry = json.dumps({URI: {"type": "object", "properties": {
        "id": {"type": "integer"}, "amount": {"type": "number"}},
        "required": ["id", "amount"], "additionalProperties": False}}).encode()
    cases = [
        ("exact", b'{"payload":{"id":42,"amount":1.125}}', 0, 0),
        ("integer_rounding", b'{"payload":{"id":9007199254740993,"amount":1.125}}', 1, 1),
        ("decimal_rounding", b'{"payload":{"id":42,"amount":9007199254740993.125}}', 1, 1),
        ("both_rounding", b'{"payload":{"id":9007199254740993,"amount":0.10000000000000001}}', 1, 2),
    ]
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        rp, gp, ap, pp = (folder / x for x in ("root", "registry", "raw", "parsed"))
        rp.write_bytes(root)
        gp.write_bytes(registry)
        cmd = [sys.executable, "-B", str(ROOT / "registry_receipt.py"),
               str(rp), str(gp), str(ap), "--require-root-sha256", sha(root),
               "--require-registry-sha256", sha(registry)]
        rows = []
        for label, raw, expected_exit, changed in cases:
            ap.write_bytes(raw)
            parsed = subprocess.run(
                ["node", "-e", "let s=require('fs').readFileSync(0,'utf8');process.stdout.write(JSON.stringify(JSON.parse(s)))"],
                input=raw, capture_output=True, check=True, timeout=15).stdout
            pp.write_bytes(parsed)
            plain = subprocess.run(cmd, capture_output=True, timeout=15)
            result = subprocess.run(cmd + ["--parsed", str(pp)], capture_output=True, timeout=15)
            row = json.loads(result.stdout)
            assert plain.returncode == 0 and row["arguments_valid"] and row["parsed_valid"]
            assert result.returncode == expected_exit and row["differences"] == {"missing": 0, "added": 0, "changed": changed}
            assert row["dispatch_authorized"] is False
            rows.append({"case": label, "raw_only_exit": plain.returncode,
                         "both_schema_valid": True, "changed": changed,
                         "handoff_exit": result.returncode})
        for bad, expected in [(b'{"payload":{"id":42,"amount":"1"}}', 1),
                              (b'{"payload":{"id":42,"id":43,"amount":1}}', 2),
                              (b'{"payload":{"id":42,"amount":1,"extra":0}}', 1)]:
            ap.write_bytes(cases[0][1])
            pp.write_bytes(bad)
            q = subprocess.run(cmd + ["--parsed", str(pp)], capture_output=True, timeout=15)
            assert q.returncode == expected
        gp.write_bytes(registry.replace(b'integer', b'number'))
        q = subprocess.run(cmd + ["--parsed", str(pp)], capture_output=True, timeout=15)
        assert q.returncode == 2
        return {"cases": rows, "malformed_or_invalid_parsed_controls": 3,
                "wrong_registry_pin_exit": q.returncode, "network_requests": 0}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
