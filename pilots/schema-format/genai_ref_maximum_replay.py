"""Native reference-use annotation and constraint projection, offline only."""
import json,sys,ssl,asyncio
from google import genai
from google.genai import types
from jsonschema import Draft202012Validator
import httpx2
from genai_ref_maximum_review import load,compare

TLS=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
def offline(event,args):
 if event in {"socket.connect","socket.getaddrinfo"}:raise AssertionError("network forbidden")

def wire(schema,raw,runner):
    requests=[]
    def recv(req):
        assert req.url.host=="127.0.0.1" and req.url.port==1 and req.method=="POST"
        requests.append(json.loads(req.content)["generationConfig"])
        return httpx2.Response(200,json={"candidates":[{"content":{"role":"model","parts":[{"text":"{}"}]},"finishReason":"STOP"}]})
    with httpx2.Client(transport=httpx2.MockTransport(recv),trust_env=False,verify=TLS) as s:
      async def arecv(req):return recv(req)
      a=httpx2.AsyncClient(transport=httpx2.MockTransport(arecv),trust_env=False,verify=TLS)
      c=genai.Client(api_key="fictional",http_options={"base_url":"http://127.0.0.1:1","httpx_client":s,"httpx_async_client":a})
      try:
        args={"response_json_schema":schema} if raw else {"response_schema":schema}
        c.models.generate_content(model="fixture",contents="fictional",config={"response_mime_type":"application/json",**args})
      finally:runner.run(c.aio.aclose());c.close()
    assert len(requests)==1
    return requests[0]
def validity_cases(runner):
 rows={}
 for shared in (10,20):
  for local in (10,20):
   source={"type":"object","$defs":{"Value":{"type":"integer","maximum":shared}},"properties":{"measure":{"$ref":"#/$defs/Value","maximum":local}},"required":["measure"]}
   vals=[{"measure":x} for x in (0,10,11,20,21)]
   converted=types.Schema.from_json_schema(json_schema=types.JSONSchema.model_validate(source))
   native_config=wire(converted,False,runner);direct_config=wire(source,True,runner)
   native=native_config["responseSchema"];direct=direct_config["responseJsonSchema"]
   approved=Draft202012Validator(source)
   got=Draft202012Validator(direct)
   # Evaluate only the observed integer maximum projection, not the whole Gemini schema as JSON Schema.
   ceiling=native["properties"]["measure"]["maximum"]
   expected=[approved.is_valid(x) for x in vals]
   direct_results=[got.is_valid(x) for x in vals]
   projected=[x["measure"]<=ceiling for x in vals]
   overwrite=[x["measure"]<=local for x in vals]
   assert direct_results==expected
   native_receipt=compare(source,load(json.dumps(native_config).encode()))
   direct_receipt=compare(source,load(json.dumps(direct_config).encode()))
   assert direct_receipt["matched"] and native_receipt["matched"]==(projected==expected)
   rows[f"{shared}:{local}"]={"native_receipt":native_receipt,"direct_receipt":direct_receipt,"source":expected,"direct":direct_results,"converted_maximum":ceiling,"converted":projected,"naive_override":overwrite}
 return rows
if __name__=="__main__":
 # Windows creates an internal socket pair when initializing its event loop.
 # Initialize that loop once, before the experiment, and keep network denial
 # active for every mock request and client cleanup.
 with asyncio.Runner() as runner:
  runner.get_loop()
  sys.addaudithook(offline)
  v=validity_cases(runner)
 print(json.dumps({"sdk":genai.__version__,"requests":2*len(v),"constraints":v},sort_keys=True,indent=2))
