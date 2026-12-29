"""Fictional strict-schema nullable contract comparison at actual SDK wire boundary."""
import json,hashlib,sys
from pathlib import Path
from schema_semantic_probe_receipt import review,review_wire,select_wire_schema
from referencing import Registry
from typing import Optional,List
import openai,httpx2,pydantic,jsonschema
from pydantic import BaseModel,Field,StrictStr,StrictInt

class Child(BaseModel):
    label: Optional[StrictStr] = Field(...)
class Fixture(BaseModel):
    note: Optional[StrictStr] = Field(...)
    limit: Optional[StrictInt] = Field(...)
    labels: Optional[List[Optional[StrictStr]]] = Field(...)
    child: Optional[Child] = Field(...)

baseline={"note":"note","limit":3,"labels":["x"],"child":{"label":"y"}}
cases=[
 ("all_present",baseline,True),
 ("note_null",{**baseline,"note":None},True),
 ("limit_null",{**baseline,"limit":None},True),
 ("array_null",{**baseline,"labels":None},True),
 ("array_item_null",{**baseline,"labels":["x",None]},True),
 ("child_null",{**baseline,"child":None},True),
 ("nested_label_null",{**baseline,"child":{"label":None}},True),
 ("all_null",{k:None for k in baseline},True),
 ("missing_note",{k:v for k,v in baseline.items() if k!="note"},False),
 ("wrong_note_type",{**baseline,"note":3},False),
 ("wrong_limit_type",{**baseline,"limit":"3"},False),
 ("wrong_array_item_type",{**baseline,"labels":[True]},False),
 ("wrong_nested_type",{**baseline,"child":{"label":3}},False),
 ("wrong_extra",{**baseline,"extra":True},False),
]
def capture(kind):
    captures=[]
    path="/v1/responses" if kind=="responses" else "/v1/chat/completions"
    def handler(req):
        if req.url.host!="fixture.invalid" or req.url.path!=path:raise RuntimeError("unexpected request")
        captures.append(bytes(req.content))
        return httpx2.Response(400,json={"error":{"message":"fictional capture only"}})
    with openai.OpenAI(api_key="fixture",base_url="https://fixture.invalid/v1",max_retries=0,http_client=httpx2.Client(transport=httpx2.MockTransport(handler),trust_env=False)) as client:
        try:
            if kind=="responses":client.responses.parse(model="fictional",input="test",text_format=Fixture)
            else:client.chat.completions.parse(model="fictional",messages=[{"role":"user","content":"test"}],response_format=Fixture)
        except openai.BadRequestError:pass
        else:raise RuntimeError("mock should stop after capturing schema")
    if len(captures)!=1:raise RuntimeError("one request expected")
    return captures[0]

if sys.argv[1:]==["--wire"]:
    probe_raw=Path(__file__).with_name("nullable-probes.json").read_bytes()
    pin=hashlib.sha256(probe_raw).hexdigest()
    output={}
    for kind in ("responses","chat"):
        request=capture(kind)
        receipt=review_wire(request,probe_raw,pin,kind)
        expected_matches=7 if pydantic.VERSION.startswith("1.") else 14
        if receipt["matched_count"]!=expected_matches:raise RuntimeError("native wire matrix changed")
        output[kind]=receipt
    print(json.dumps({"versions":{"openai":openai.__version__,"httpx2":httpx2.__version__,"pydantic":pydantic.VERSION},"receipts":output},indent=2,sort_keys=True))
    raise SystemExit(0)
if sys.argv[1:]:raise SystemExit("unexpected arguments")
schema=select_wire_schema(json.loads(capture("responses")),"responses")
jsonschema.Draft202012Validator.check_schema(schema)
validator=jsonschema.Draft202012Validator(schema,registry=Registry())
raw=lambda v:json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
probe_raw=raw({"cases":[{"instance":value,"expected_valid":want} for _,value,want in cases]})
if probe_raw!=Path(__file__).with_name("nullable-probes.json").read_bytes():
    raise RuntimeError("independently enumerated probe roster changed")
receipt=review(raw(schema),probe_raw,hashlib.sha256(probe_raw).hexdigest())
rows=[]
for name,value,want in cases:
    try:
        if hasattr(Fixture,"model_validate"):Fixture.model_validate(value)
        else:Fixture.parse_obj(value)
        model_valid=True
    except pydantic.ValidationError:model_valid=False
    errors=list(validator.iter_errors(value));wire_valid=not errors
    rows.append({"name":name,"expected":want,"model_valid":model_valid,"wire_valid":wire_valid,"matches":wire_valid==want})
if [r["wire_valid"] for r in rows]!=[p["observed_valid"] for p in receipt["probes"]]:
    raise RuntimeError("independent native schema verdict differs from bounded receipt")
expected_matches=7 if pydantic.VERSION.startswith("1.") else 14
if receipt["matched_count"]!=expected_matches:
    raise RuntimeError("native semantic matrix changed")
print(json.dumps({"receipt":receipt,"versions":{"openai":openai.__version__,"httpx2":httpx2.__version__,"pydantic":pydantic.VERSION,"jsonschema":"4.26.0"},"schema":schema,"cases":rows,"matches":sum(c["matches"] for c in rows)},ensure_ascii=True,indent=2,sort_keys=True))
