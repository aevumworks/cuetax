import json
from pathlib import Path
from receipt import audit
from jsonschema import Draft7Validator
ROOT=Path(__file__).parent
x=json.loads((ROOT/'observed.json').read_text())
assert len(x["rows"])==48 and x["construction_errors"]==4
r={(r["fixture"],r["helper"]):r for r in x["rows"]}
assert r["pipe","response"]["schema_allows_parser_rejects"]==["number-three"]
assert r["pipe","explicit_input_schema"]["schema_allows_parser_rejects"]==["string-true","iso-date"]
assert r["default","response"]["parser_allows_schema_rejects"]==["missing"]
assert x["actual_mock_parse"][0]["parser_accepts"] is False
assert x["actual_mock_parse"][1]["parsed"]==3
# Refuse a duplicate probe rather than silently reducing the denominator.
raw={"records":[{"fixture":"x","helper":"y","schema":{"type":"number"},
                  "probes":[{"id":"a","value":3,"parser_accepts":True}]*2}],"openai":"x","zod":"x","wire":[]}
try:audit(raw)
except ValueError:pass
else:raise AssertionError("duplicate probe accepted")
print("48 helper/fixture cases and independent controls verified")
