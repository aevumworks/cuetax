"""Actual Gemini SDK distinct wire payloads despite matching function names."""
import asyncio
import copy
import json

from google import genai
from google.genai import types
import httpx2

from declaration_receipt import review,sha


def raw(x):return json.dumps(x,sort_keys=True).encode()


def schema(kind,minimum=None):
    p={"type":kind}
    if minimum is not None:p["minimum"]=minimum
    return {"type":"object","properties":{"value":p},"required":["value"],"additionalProperties":False}


APPROVED=[
    {"name":"inspect","description":"inspect fixture",
     "parameters_json_schema":schema("integer",9007199254740993),
     "response_json_schema":{"type":"string"}},
    {"name":"report","description":"report fixture","parameters_json_schema":schema("string")}]
PLAN=raw({"max_declarations":2,"groups":[{"required":True,"names":["inspect","report"]}]})
PIN=sha(PLAN)
APPROVAL=raw(APPROVED)
APPROVAL_PIN=sha(APPROVAL)


async def capture(declarations,packed,asynchronous):
    observed=[]
    def handler(req):
        if req.url.host!="fixture.invalid" or req.method!="POST":
            raise ValueError("unexpected fictional request")
        observed.append(req.content)
        return httpx2.Response(200,json={"candidates":[{
            "content":{"role":"model","parts":[{"text":"fixture"}]},"finishReason":"STOP"}]})
    native=[types.FunctionDeclaration.model_validate(d) for d in declarations]
    tools=[types.Tool(function_declarations=native)] if packed else [
        types.Tool(function_declarations=[d]) for d in native]
    config=types.GenerateContentConfig(tools=tools,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler),trust_env=False) as a:
        with httpx2.Client(transport=httpx2.MockTransport(handler),trust_env=False) as s:
            with genai.Client(api_key="fictional",vertexai=False,http_options=types.HttpOptions(
                    base_url="https://fixture.invalid",httpx_client=s,httpx_async_client=a)) as c:
                args={"model":"gemini-fixture","contents":"fictional","config":config}
                if asynchronous:
                    async with c.aio as client:await client.models.generate_content(**args)
                else:c.models.generate_content(**args)
    if len(observed)!=1:raise ValueError("expected one actual mock request")
    return observed[0]


async def replay():
    swap=copy.deepcopy(APPROVED)
    swap[0]["parameters_json_schema"],swap[1]["parameters_json_schema"]=(
        swap[1]["parameters_json_schema"],swap[0]["parameters_json_schema"])
    description=copy.deepcopy(APPROVED);description[0]["description"]="different fixture"
    legacy=copy.deepcopy(APPROVED)
    legacy[1].pop("parameters_json_schema")
    legacy[1]["parameters"]={"type":"OBJECT","properties":{"value":{"type":"STRING"}},
                             "required":["value"],"additional_properties":False}
    response=copy.deepcopy(APPROVED);response[0].pop("response_json_schema")
    rounded=copy.deepcopy(APPROVED)
    rounded[0]["parameters_json_schema"]["properties"]["value"]["minimum"]=9007199254740992
    rows=[]
    for case,docs,packed,match in (
        ("exact",APPROVED,True,True),("split",APPROVED,False,True),
        ("swapped_schemas",swap,True,False),("description_changed",description,True,False),
        ("legacy_representation",legacy,True,False),("response_removed",response,True,False),
        ("adjacent_large_integer",rounded,True,False)):
        a=review(PLAN,APPROVAL,await capture(docs,packed,False),PIN,APPROVAL_PIN)
        b=review(PLAN,APPROVAL,await capture(docs,packed,True),PIN,APPROVAL_PIN)
        if (a!=b or not a["roster_matches"] or a["matched"]!=match
                or a["declaration_count"]!=2):
            raise ValueError("unexpected native declaration identity "+case)
        rows.append({"case":case,"receipt":a})
    return {"sdk":genai.__version__,"httpx2":httpx2.__version__,
            "actual_mock_requests":14,"network_requests":0,"rows":rows}


if __name__=="__main__":print(json.dumps(asyncio.run(replay()),sort_keys=True,indent=2))
