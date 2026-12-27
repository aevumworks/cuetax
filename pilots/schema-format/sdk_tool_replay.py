"""Actual OpenAI SDK public parse method over a mock-only transport."""
import json
from pathlib import Path

import httpx2
import openai
from jsonschema import Draft202012Validator
from pydantic import BaseModel, ConfigDict, ValidationError
from referencing import Registry

from coercion_receipt import loads,same_value
from object_handoff_receipt import scalar
from tool_argument_gate import review as exact_review


class Query(BaseModel):
    model_config=ConfigDict(extra="forbid")
    id:int
    note:str|None
    limit:int=10


CASES=[
    ("approved",'{"id":1,"note":null,"limit":10}'),
    ("missing_declared_required_default",'{"id":1,"note":null}'),
    ("quoted_integer",'{"id":"1","note":null,"limit":10}'),
    ("integral_float",'{"id":1.0,"note":null,"limit":10}'),
    ("missing_nullable",'{"id":1,"limit":10}'),
    ("unexpected_extra",'{"id":1,"note":null,"limit":10,"extra":"fixture"}'),
    ("wrong_null",'{"id":null,"note":null,"limit":10}'),
    ("duplicate_key",'{"id":1,"id":2,"note":null,"limit":10}'),
    ("invalid_json",'{"id":'),
]


def argument_guard(raw, schema):
    # Fixed trusted generated schema; no resolver can access a remote resource.
    # This fixture guard deliberately restricts the object to flat scalar values.
    try:
        if len(raw.encode("utf-8"))>4096:return None,False
        value=loads(raw)
        if not isinstance(value,dict) or len(value)>64 or any(not scalar(v) for v in value.values()):
            return None,False
    except (ValueError,UnicodeError,RecursionError):
        return None,False
    validator=Draft202012Validator(schema,registry=Registry())
    return value,validator.is_valid(value)


def replay():
    tool=openai.pydantic_function_tool(Query,name="query")
    wire_tool=json.loads(json.dumps(tool))
    schema=wire_tool["function"]["parameters"]
    Draft202012Validator.check_schema(schema)
    assert wire_tool["function"]["strict"] is True
    assert schema["required"]==["id","note","limit"]
    assert schema["additionalProperties"] is False
    results=[]
    for label,arguments in CASES:
        original,guard=argument_guard(arguments,schema)
        modes={}
        for mode,active_tool in (("typed",tool),("raw",wire_tool)):
            requests=[]
            def handle(request):
                # No real API credentials, network or model. The invalid domain is
                # never resolved; mock transport is the only transport.
                assert request.method=="POST" and request.url.path=="/v1/chat/completions"
                body=json.loads(request.content)
                assert body["tools"]==[wire_tool]
                requests.append(True)
                return httpx2.Response(200,json={"id":"chatcmpl-fixture","object":"chat.completion",
                    "created":0,"model":"fixture","choices":[{"index":0,"finish_reason":"tool_calls",
                    "message":{"role":"assistant","content":None,"tool_calls":[{"id":"call_fixture",
                    "type":"function","function":{"name":"query","arguments":arguments}}]}}]})
            with httpx2.Client(transport=httpx2.MockTransport(handle),trust_env=False) as http:
                with openai.OpenAI(api_key="fictional-offline-key",base_url="https://fixture.invalid/v1",
                                   http_client=http,max_retries=0) as client:
                    try:
                        completion=client.chat.completions.parse(model="fixture",
                            messages=[{"role":"user","content":"fixture"}],tools=[active_tool])
                    except (ValidationError,json.JSONDecodeError):
                        parsed=None;accepted=False
                    else:
                        parsed=completion.choices[0].message.tool_calls[0].function.parsed_arguments
                        accepted=True
            assert len(requests)==1
            if accepted:
                result=parsed.model_dump(mode="json") if isinstance(parsed,BaseModel) else parsed
                assert isinstance(result,dict)
                preserved=(None if original is None else
                           original.keys()==result.keys() and all(same_value(original[k],result[k]) for k in original))
                after=Draft202012Validator(schema,registry=Registry()).is_valid(result)
            else:
                preserved=None;after=None
            exact=exact_review(json.dumps(schema).encode(),arguments.encode(),
                               json.dumps(result).encode() if accepted else None)
            assert exact["arguments_valid"]==guard
            ready=accepted and exact["matched"]
            modes[mode]={"exact_argument_gate":ready,"native_accepted":accepted,"parsed_schema_accepted":after,
                         "parsed_fields_preserved":preserved,"guard_and_preserved":guard and accepted and preserved is True,
                         "mock_requests":len(requests)}
        results.append({"case":label,"raw_guard":guard,**modes})
    return {"sdk":openai.__version__,"wire_schema":schema,"strict":True,"cases":results}


if __name__=="__main__":
    actual=replay()
    expected=json.loads(Path(__file__).with_name("observed-sdk-tool.json").read_text())
    assert actual==expected
    print(json.dumps(actual,sort_keys=True))
