import json
from pathlib import Path
x=json.loads((Path(__file__).parent/"observed-wire-domain.json").read_text())
safe=[r for r in x["rows"] if r["fixture"]!="broad_control"]
broad=[r for r in x["rows"] if r["fixture"]=="broad_control"]
assert len(safe)==28 and len(broad)==4 and x["construction_errors"]==0
assert all(not r["schema_allows_parser_rejects"] and not r["parser_allows_schema_rejects"] and r["both_accept"] for r in safe)
assert sum(len(r["both_accept"]) for r in safe)==68
assert sum(len(r["schema_allows_parser_rejects"]) for r in broad)==16
assert [r["parser_accepts"] for r in x["actual_mock_parse"]]==[False,True,False]
assert x["actual_mock_parse"][1]["wire_value"]=="3" and x["actual_mock_parse"][1]["domain_value"]==3
print("28 constrained wire contracts; 68 positive probes; 16 broad-control gaps")
