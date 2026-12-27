"""Native same-version jsonschema actual checker and optional dependency replay."""
import json
import sys
from pathlib import Path
import subprocess
import tempfile
from format_receipt import review

def cases():
    s=lambda f:{"type":"string","format":f}
    return {
        "bad_uuid":(s("uuid"),"not-uuid"),
        "valid_uuid":(s("uuid"),"12345678-1234-1234-1234-123456789abc"),
        "bad_datetime":(s("date-time"),"not-a-date"),
        "valid_datetime":(s("date-time"),"2026-01-02T03:04:05Z"),
        "unknown":(s("invented-format"),"test"),
        "absent_optional":({"type":"object","properties":{"when":s("date-time")}},{}),
        "nonstring_format":({"format":"uuid"},7),
        "branch_bypass":({"anyOf":[s("uuid"),{"const":"fallback"}]},"fallback"),
        "bad_uri":(s("uri"),"not a uri"),
    }

def replay():
    return {name:review(schema,value) for name,(schema,value) in cases().items()}

if __name__=="__main__":
    if sys.argv[1:] not in (["base"],["date-extra"]):raise SystemExit("usage: replay.py base|date-extra")
    result=replay()
    expected_date=(sys.argv[1]=="date-extra")
    assert result["bad_datetime"]["formats"][0]["registered"] is expected_date
    assert result["bad_datetime"]["checker_enabled_valid"] is not expected_date
    assert result["bad_uuid"]["checker_enabled_valid"] is False
    assert result["bad_uuid"]["default_valid"] is True
    assert result["unknown"]["checker_enabled_valid"] and not result["unknown"]["all_declared_formats_registered"]
    assert result["absent_optional"]["formats"][0]["calls"]==0
    assert result["nonstring_format"]["formats"][0]["string_calls"]==0
    assert result["branch_bypass"]["checker_enabled_valid"] and result["branch_bypass"]["formats"][0]["checker_failures"]==1
    assert not result["bad_uri"]["all_declared_formats_registered"]
    for schema in ({"$ref":"https://example.invalid/nope"},{"pattern":"x"},{"$schema":"http://json-schema.org/draft-07/schema#"}):
        try:review(schema,"x")
        except ValueError:pass
        else:raise AssertionError("unsupported schema accepted")
    expected=Path(__file__).with_name("observed-date-extra.json" if expected_date else "observed-core.json")
    assert result==json.loads(expected.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);schema=root/"schema.json";instance=root/"instance.json"
        schema.write_text(json.dumps({"format":"invented-format"}),encoding="utf-8")
        instance.write_text(json.dumps("private-test-value"),encoding="utf-8")
        cmd=[sys.executable,"-B",str(Path(__file__).with_name("format_receipt.py")),str(schema),str(instance)]
        out=subprocess.run(cmd,capture_output=True,text=True)
        assert out.returncode==0 and "private-test-value" not in out.stdout
        out=subprocess.run(cmd+["--require-known-formats"],capture_output=True,text=True)
        assert out.returncode==1 and not json.loads(out.stdout)["all_declared_formats_registered"]
        schema.write_text('{"format":"uuid","format":"date"}',encoding="utf-8")
        assert subprocess.run(cmd,capture_output=True).returncode==2
        schema.write_text("{}",encoding="utf-8")
        instance.write_text("1e99999",encoding="utf-8")
        assert subprocess.run(cmd,capture_output=True).returncode==2
    print(json.dumps(result,indent=2,sort_keys=True))
