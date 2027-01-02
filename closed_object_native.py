"""Actual public SDK tool schemas and intercepted Responses declarations."""
import json,ssl,sys
import openai,httpx2,pydantic
from pydantic import ConfigDict,create_model
from openai._base_client import get_platform
from closed_object_receipt import inspect_schema

def models():
    for mode in ("allow","ignore","forbid"):
        a=create_model("Leaf"+mode,__config__=ConfigDict(extra=mode),label=(str,...))
        yield mode,"top",a
        yield mode,"nested",create_model("Nested"+mode,item=(a,...))
        yield mode,"array",create_model("Array"+mode,items=(list[a],...))
        yield mode,"union",create_model("Union"+mode,item=(a|str,...))
    yield "map","typed-dict",create_model("TypedMap",values=(dict[str,int],...))
    yield "map","untyped-dict",create_model("UntypedMap",values=(dict,...))

def main():
    get_platform();tls=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    def offline(event,args):
        if event in {"socket.connect","socket.getaddrinfo"}:raise AssertionError("network forbidden")
    sys.addaudithook(offline)
    rows=[]
    for mode,shape,model in models():
        tool=openai.pydantic_function_tool(model)["function"]["parameters"]
        sent=[]
        def handler(req):
            assert req.method=="POST" and req.url.path=="/v1/responses"
            sent.append(json.loads(req.content))
            return httpx2.Response(200,json={"id":"fixture","object":"response","created_at":0,"model":"fixture",
                "status":"queued","output":[],"parallel_tool_calls":True,"tool_choice":"auto","tools":[]})
        with openai.OpenAI(api_key="fictional",base_url="https://fixture.invalid/v1",max_retries=0,
            http_client=httpx2.Client(transport=httpx2.MockTransport(handler),trust_env=False,verify=tls)) as c:
            c.responses.parse(model="fixture",input="fictional",text_format=model,background=True)
        assert len(sent)==1
        wire=sent[0]["text"]["format"]["schema"]
        tool_receipt,wire_receipt=inspect_schema(tool),inspect_schema(wire)
        assert tool_receipt==wire_receipt
        rows.append(dict(mode=mode,shape=shape,tool=tool,wire=wire,receipt=wire_receipt))
    print(json.dumps(dict(openai=openai.__version__,pydantic=pydantic.__version__,observations=rows),sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
