"""Actual two-round mock AFC: locate the first altered continuation."""
import asyncio
import hashlib
import json
import logging

import httpx2
from google import genai
from google.genai import types
from chain_receipt import capture, verify
from context_receipt import decode

BASE=[{"role":"user","parts":[{"text":"first 图"}]},
      {"role":"model","parts":[{"text":"middle"}]},
      {"role":"user","parts":[{"text":"last 😀"}]}]


def tail(query):
    return [{"role":"model","parts":[{"functionCall":{"name":"lookup","args":{"query":query}}}]},
            {"role":"user","parts":[{"functionResponse":{"name":"lookup","response":{"result":"fictional:"+query}}}]}]


APPROVED={"steps":[{"id":"initial","append":BASE},{"id":"round1","append":tail("one")},
                   {"id":"round2","append":tail("two")}]}
RAW=json.dumps(APPROVED,ensure_ascii=False).encode("utf8")
MANIFEST=capture(RAW,hashlib.sha256(RAW).hexdigest())


def response_for(i):
    if i <= 2:
        parts=[{"functionCall":{"name":"lookup","args":{"query":("one","two")[i-1]}}}]
    else:
        parts=[{"text":"fixture"}]
    return {"candidates":[{"content":{"role":"model","parts":parts},"finishReason":"STOP"}]}


async def replay(typed, streaming, asynchronous):
    sent=[]
    local_calls=[]
    def lookup(query:str)->str:
        """Pure local fictional lookup."""
        local_calls.append(query)
        return "fictional:"+query
    def handle(request):
        assert request.url.host=="fixture.invalid"
        sent.append(json.loads(request.content))
        assert len(sent)<=3
        response=response_for(len(sent))
        if streaming:
            return httpx2.Response(200,headers={"content-type":"text/event-stream"},
                                   content="data: "+json.dumps(response)+"\n\n")
        return httpx2.Response(200,json=response)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handle),trust_env=False) as a:
        with httpx2.Client(transport=httpx2.MockTransport(handle),trust_env=False) as s:
            with genai.Client(api_key="fictional",vertexai=False,http_options=types.HttpOptions(
                base_url="https://fixture.invalid",httpx_client=s,httpx_async_client=a)) as client:
                mid=types.Content.model_validate(BASE[1]) if typed else BASE[1]
                params={"model":"gemini-fixture","contents":["first 图",mid,"last 😀"],
                        "config":types.GenerateContentConfig(tools=[lookup])}
                if asynchronous:
                    async with client.aio as cli:
                        if streaming:
                            responses=[x async for x in await cli.models.generate_content_stream(**params)]
                        else:
                            responses=[await cli.models.generate_content(**params)]
                elif streaming:
                    responses=list(client.models.generate_content_stream(**params))
                else:
                    responses=[client.models.generate_content(**params)]
                assert responses[-1].text=="fixture"
    assert local_calls==["one","two"] and len(sent)==3
    def review(requests):
        return verify(MANIFEST,decode(json.dumps({"requests":requests},ensure_ascii=False).encode("utf8")))
    observed=dict(zip(("initial","round1","round2"),sent))
    receipt=review(observed)
    missing=review({k:v for k,v in observed.items() if k!="round1"})
    assert missing["status"]=="unverified" and "round1" in missing["step_ids_by_status"]["unverified"]
    if typed:
        assert receipt["matched"]
    else:
        # On current SDK both followups retain the first reorder.
        # A patched library may make them match; preserve observed results.
        assert receipt["steps"][0]["status"]=="matches"
    return {"receipt":receipt,"missing_middle":missing,"local_calls":len(local_calls),
            "requests":len(sent)}


async def main():
    results={}
    for typed in (False,True):
        for streaming in (False,True):
            for asynchronous in (False,True):
                name=("typed" if typed else "dict")+"-"+("stream" if streaming else "plain")+"-"+("async" if asynchronous else "sync")
                results[name]=await replay(typed,streaming,asynchronous)
    return {"google_genai":genai.__version__,"httpx2":httpx2.__version__,
            "live_requests":0,"invocations":len(results),"cases":results}


if __name__=="__main__":
    logging.getLogger("google_genai").setLevel(logging.ERROR)
    print(json.dumps(asyncio.run(main()),sort_keys=True,indent=2))
