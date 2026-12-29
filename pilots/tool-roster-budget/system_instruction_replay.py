"""Capture two actual fictional AFC requests, never a provider or external tool."""
import asyncio
import json
import copy
from system_instruction_receipt import review,sha
from declaration_receipt import review as declaration_review

import httpx2
from google import genai
from google.genai import types


def text(role,*parts):
    return {"role":role,"parts":[{"text":p} for p in parts]}


async def invoke(policy,asynchronous):
    typed=True;changed=False
    wire=[];calls=[]
    def lookup(value:str)->dict:
        """Look up a fictional value."""
        calls.append(value)
        return {"echo":value}
    if changed:
        lookup.__doc__="Different fictional description."
    middle=text("model","mid")
    contents=["first",types.Content.model_validate(middle) if typed else middle,"second"]
    call={"role":"model","parts":[{"functionCall":{"name":"lookup","args":{"value":"x"}}}]}
    def handler(req):
        if req.url.host!="fixture.invalid" or req.method!="POST":
            raise ValueError("unexpected mock request")
        body=json.loads(req.content)
        # Retain only the two scoped fictional declarations and contents.
        wire.append({"contents":body["contents"],"tools":body["tools"],
                     **({"systemInstruction":body["systemInstruction"]} if "systemInstruction" in body else {})})
        if len(wire)>2:raise ValueError("unexpected continuation")
        return httpx2.Response(200,json={"candidates":[{"content":call if len(wire)==1
            else text("model","finished"),"finishReason":"STOP"}]})
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler),trust_env=False) as a:
        with httpx2.Client(transport=httpx2.MockTransport(handler),trust_env=False) as s:
            client=genai.Client(api_key="fictional",vertexai=False,http_options=types.HttpOptions(
                base_url="https://fixture.invalid",httpx_client=s,httpx_async_client=a))
            try:
                args={"model":"gemini-fixture","contents":contents,"config":{
                    "tools":[lookup],"automatic_function_calling":{"maximum_remote_calls":2}}}
                if policy is not None: args["config"]["system_instruction"]=policy
                response=await client.aio.models.generate_content(**args) if asynchronous else client.models.generate_content(**args)
                if response.text!="finished":raise ValueError("mock reply differs")
            finally:
                await client.aio.aclose();client.close()
    if len(wire)!=2 or calls!=["x"]:raise ValueError("unexpected fixture behavior")
    return {"mode":"async" if asynchronous else "sync","policy":policy,
            "fictional_tool_calls":len(calls),"requests":wire}


async def replay():
    if (genai.__version__,httpx2.__version__)!=("3.12.0","2.18.2"):
        raise ValueError("pinned SDK versions required")
    rows=[await invoke(policy,asynchronous) for policy in (
          "Fictional scope: echo only.", "Fictional scope: summarize only.",
          None, ["Fictional scope:", "echo only."], ["echo only.", "Fictional scope:"])
          for asynchronous in (False,True)]
    def raw(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
    approved=raw({"request_count":2,"systemInstruction":{
        "role":"user","parts":[{"text":"Fictional scope: echo only."}]}})
    plan=raw({"max_declarations":1,"groups":[{"required":True,"names":["lookup"]}]})
    declarations=raw([{"name":"lookup","description":"Look up a fictional value.",
        "parameters_json_schema":{"type":"object","properties":{"value":{"type":"string"}},"required":["value"]},
        "response_json_schema":{"additionalProperties":True,"type":"object"}}])
    exact=next(row["requests"] for row in rows if row["mode"]=="sync" and row["policy"]=="Fictional scope: echo only.")
    changed=copy.deepcopy(exact);changed[1]["systemInstruction"]["parts"][0]["text"]="changed second instruction"
    missing=copy.deepcopy(exact);del missing[1]["systemInstruction"]
    rows.extend([{"mode":"synthetic","policy":"second drift","requests":changed},
                 {"mode":"synthetic","policy":"omitted second","requests":missing}])
    out=[]
    for row in rows:
        req=row["requests"]
        declaration_matches=[declaration_review(plan,declarations,raw(q),sha(plan),sha(declarations))["matched"] for q in req]
        turn_equal=[q["contents"] for q in req]==[q["contents"] for q in exact]
        result=review(approved,raw({"requests":req}),sha(approved))
        matched=row["policy"]=="Fictional scope: echo only."
        available=row["policy"] not in (None,"omitted second")
        if not all(declaration_matches) or not turn_equal or (result["matched"],result["available"])!=(matched,available):
            raise ValueError("native calibration differs")
        out.append({"mode":row["mode"],"fixture":row["policy"],
                    "declaration_matches":declaration_matches,"contents_match_baseline":turn_equal,"receipt":result})
    return {"sdk":genai.__version__,"httpx2":httpx2.__version__,"rows":out,
            "matched":sum(row["receipt"]["matched"] for row in out),
            "network_requests":0}


if __name__=="__main__":print(json.dumps(asyncio.run(replay()),sort_keys=True,indent=2))
