"""Native SDK closure and structural parse versus independent reversible map decode."""
import json,ssl,sys
import openai,httpx2,pydantic
from openai._base_client import get_platform
from pydantic import BaseModel,ConfigDict,ValidationError
from closed_object_receipt import inspect_schema
from closed_integer_map import encode,decode,decode_json

class Entry(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    key:str
    decimal:str
class Envelope(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    entries:list[Entry]

cases=[
    ("exact-unicode",encode({"编号":9007199254740993,"negative":-9223372036854775808}),True),
    ("empty",encode({}),True),
    ("max-zero",encode({"large":9223372036854775807,"zero":0}),True),
    ("duplicate",{"entries":[{"key":"x","decimal":"1"},{"key":"x","decimal":"2"}]},False),
    ("noncanonical",{"entries":[{"key":"x","decimal":"01"}]},False),
    ("overflow",{"entries":[{"key":"x","decimal":"9223372036854775808"}]},False),
    ("number-token",{"entries":[{"key":"x","decimal":1}]},False),
    ("extra-field",{"entries":[{"key":"x","decimal":"1","extra":"y"}]},False),
    ("duplicate-member",'{"entries":[{"key":"x","decimal":"1","decimal":"2"}]}',False),
]

def main():
    get_platform();tls=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    def offline(event,args):
        if event in {"socket.connect","socket.getaddrinfo"}:raise AssertionError("network forbidden")
    sys.addaudithook(offline)
    tool=openai.pydantic_function_tool(Envelope)["function"]["parameters"]
    assert inspect_schema(tool)["accepted"]
    records=[]
    for name,payload,accepted in cases:
        sent=[]
        def handler(req):
            assert req.method=="POST" and req.url.path=="/v1/responses"
            sent.append(json.loads(req.content))
            msg={"id":"msg_fixture","type":"message","role":"assistant","status":"completed","phase":"final_answer",
                 "content":[{"type":"output_text","text":payload if type(payload) is str else json.dumps(payload,ensure_ascii=False),"annotations":[],"logprobs":[]}]}
            return httpx2.Response(200,json={"id":"fixture","object":"response","created_at":0,"model":"fixture",
                "status":"completed","output":[msg],"parallel_tool_calls":True,"tool_choice":"auto","tools":[]})
        parsed=None;raw=None
        with openai.OpenAI(api_key="fictional",base_url="https://fixture.invalid/v1",max_retries=0,
            http_client=httpx2.Client(transport=httpx2.MockTransport(handler),trust_env=False,verify=tls)) as c:
            try:
                response=c.responses.parse(model="fixture",input="fictional",text_format=Envelope)
                parsed=response.output_parsed;raw=response.output_text
            except ValidationError:pass
        assert len(sent)==1
        wire=sent[0]["text"]["format"]["schema"]
        assert inspect_schema(wire)["accepted"]
        good=False;decoded=None
        if parsed is not None:
            try:
                decoded=decode(parsed.model_dump(mode="json"))
                good=decode_json(raw)==decoded
            except ValueError:pass
        assert good==accepted
        if good:assert encode(decoded)==payload
        records.append(dict(case=name,structural_parse=parsed is not None,accepted=good,decoded=decoded))
    print(json.dumps(dict(openai=openai.__version__,pydantic=pydantic.__version__,tool_schema=tool,wire_schema=wire,observations=records),sort_keys=True,separators=(",",":"),ensure_ascii=False))
if __name__=="__main__":main()
