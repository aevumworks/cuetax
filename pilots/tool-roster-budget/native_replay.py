"""Actual Gemini SDK declaration envelope calibration; no provider calls."""
import asyncio
import json

from google import genai
from google.genai import types
import httpx2

from receipt import plan, review, sha


def raw(value):
    return json.dumps(value, sort_keys=True).encode()


async def capture(names, packed, asynchronous):
    observed = []
    def handler(req):
        if req.url.host != "fixture.invalid" or req.method != "POST":
            raise ValueError("unexpected fictional request")
        observed.append(req.content)
        return httpx2.Response(200, json={"candidates": [{
            "content": {"role": "model", "parts": [{"text": "fixture"}]},
            "finishReason": "STOP"}]})
    declarations = [types.FunctionDeclaration(name=n, description="fictional") for n in names]
    tools = ([types.Tool(function_declarations=declarations)] if packed else
             [types.Tool(function_declarations=[d]) for d in declarations])
    config = types.GenerateContentConfig(
        tools=tools, automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler), trust_env=False) as a:
        with httpx2.Client(transport=httpx2.MockTransport(handler), trust_env=False) as s:
            with genai.Client(api_key="fictional", vertexai=False, http_options=types.HttpOptions(
                    base_url="https://fixture.invalid", httpx_client=s, httpx_async_client=a)) as c:
                args = {"model": "gemini-fixture", "contents": "fictional", "config": config}
                if asynchronous:
                    async with c.aio as client:
                        await client.models.generate_content(**args)
                else:
                    c.models.generate_content(**args)
    if len(observed) != 1:
        raise ValueError("expected one actual mock request")
    return observed[0]


async def replay():
    ordinary = [f"tool_{i}" for i in range(400)]
    c = raw({"max_declarations": 128, "groups": [
        {"required": i < 2, "names": [n]} for i, n in enumerate(ordinary)]})
    pin = sha(c)
    grouped = raw({"max_declarations": 128, "groups":
        [{"required": False, "names": [f"optional_{i}_a", f"optional_{i}_b"]} for i in range(64)]
        + [{"required": True, "names": ["required_read", "required_verify", "required_commit"]},
           {"required": False, "names": ["optional_last"]}]})
    gp = sha(grouped)
    g = plan(grouped, gp)
    naive = [f"optional_{i}_{suffix}" for i in range(64) for suffix in ("a", "b")]
    rows = []
    for case, names, packed, contract, approved, wanted in (
        ("127", ordinary[:127], True, c, pin, False),
        ("128", ordinary[:128], True, c, pin, True),
        ("129_packed", ordinary[:129], True, c, pin, False),
        ("129_split", ordinary[:129], False, c, pin, False),
        ("400_packed", ordinary, True, c, pin, False),
        ("128_distinct_129_declarations", ordinary[:128] + [ordinary[0]], True, c, pin, False),
        ("naive_128", naive, True, grouped, gp, False),
        ("required_group_plan", g["selected"], True, grouped, gp, True),
    ):
        sync = review(contract, await capture(names, packed, False), approved)
        async_ = review(contract, await capture(names, packed, True), approved)
        if sync != async_ or sync["matched"] != wanted or sync["declaration_count"] != len(names):
            raise ValueError("native envelope mismatch " + case)
        # Native 3.12.0 combines split ordinary function wrappers into one wire wrapper.
        if sync["wrapper_count"] != 1:
            raise ValueError("unexpected observed wrapper count")
        rows.append({"case": case, "input_wrappers": 1 if packed else len(names), "receipt": sync})
    if (rows[6]["receipt"]["required_missing"] != 3 or rows[7]["receipt"]["required_missing"] != 0
            or len(g["selected"]) != 128 or len(g["omitted_groups"]) != 2):
        raise ValueError("mandatory group control mismatch")
    return {"sdk": genai.__version__, "httpx2": httpx2.__version__, "actual_mock_requests": 16,
            "network_requests": 0, "rows": rows}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(replay()), sort_keys=True, indent=2))
