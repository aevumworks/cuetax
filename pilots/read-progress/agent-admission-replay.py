"""Actual Agents SDK runner with scripted model and approved local read tool."""
import asyncio
import json
from importlib.metadata import version
from agents import Agent, Runner, RunConfig, ToolsToFinalOutputResult, function_tool, MaxTurnsExceeded
from agents.testing import ScriptedModel,function_call
from agents import set_trace_provider,set_tracing_disabled
from agents.tracing.provider import DefaultTraceProvider
# No default network exporter is constructed.
set_trace_provider(DefaultTraceProvider())
set_tracing_disabled(True)
from reader import ApprovedReader
from receipt import sha

async def trial(name,turns,bounded):
    source=bytes(range(256))
    c={"source_sha256":sha(source),"start":0,"end":256,"max_calls":8,"max_zero_gain_streak":2,
       "max_total_return_bytes":512,"max_requests":12}
    raw=json.dumps(c).encode();reader=ApprovedReader(raw,source,sha(raw))
    calls=[];lock=asyncio.Lock()
    @function_tool
    async def read_range(offset:int,length:int)->str:
        """Read the selected bytes from the invented fixture."""
        async with lock:
            verdict,data=reader.read(offset,length)
            calls.append(verdict)
            return json.dumps({"status":verdict,"bytes":data.hex()})

    async def decide(_ctx,results):
        state=reader.status()
        if state["complete"]:
            return ToolsToFinalOutputResult(True,"coverage_complete")
        if state["requests"]>=c["max_requests"]:
            return ToolsToFinalOutputResult(True,"request_budget_incomplete")
        return ToolsToFinalOutputResult(False)

    steps=[]
    for i,requests in enumerate(turns):
        steps.append([function_call("read_range",{"offset":x,"length":n},call_id=f"c{i}-{j}") for j,(x,n) in enumerate(requests)])
    model=ScriptedModel(steps)
    a=Agent(name="fixture",model=model,tools=[read_range],
        tool_use_behavior=decide if bounded else "run_llm_again")
    try:
        result=await Runner.run(a,"Read the invented fixture.",max_turns=len(turns),
                               run_config=RunConfig(tracing_disabled=True))
        final=result.final_output
    except MaxTurnsExceeded:
        final="max_turns_exceeded"
    return {"case":name,"model_calls":len(model.calls),"tool_requests":len(calls),
            "final":final,"state":reader.status(),"denied":sum(x!="admitted" for x in calls)}

async def main():
    if version("openai-agents")!="0.30.0":raise RuntimeError("SDK pin")
    micro=[[(i,1)] for i in range(20)]
    pages=[[(i,64)] for i in range(0,256,64)]
    mixed=[[(0,64)],[(0,64)],[(0,64)],[(300,64),(64,64)],[(128,64),(192,64)]]
    rows=[await trial("default_micro",micro,False),await trial("bounded_micro",micro,True),
          await trial("useful_pages",pages,True),await trial("mixed_batch_recovers",mixed,True)]
    assert rows[0]["model_calls"]==20 and rows[0]["final"]=="max_turns_exceeded"
    assert rows[1]["model_calls"]==12 and rows[1]["state"]["calls"]==8 and rows[1]["final"]=="request_budget_incomplete"
    assert rows[2]["model_calls"]==4 and rows[2]["final"]=="coverage_complete"
    assert rows[3]["model_calls"]==5 and rows[3]["final"]=="coverage_complete" and rows[3]["denied"]==1
    print(json.dumps({"sdk":version("openai-agents"),"provider_called":False,"cases":rows},sort_keys=True))
if __name__=="__main__":asyncio.run(main())
