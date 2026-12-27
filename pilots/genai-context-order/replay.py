"""Mock-only native Gemini request-context order across a tool continuation."""
import asyncio
import hashlib
import json
import logging

import httpx2
from google import genai
from google.genai import types
from context_receipt import compare, decode, review
from compact_receipt import capture, verify

# Only invented contents, a local pure callable and an in-memory response.
CASES = {
    "one_content": [
        "first 图", {"role": "model", "parts": [{"text": "middle"}]}, "second 😀",
    ],
    "two_contents": [
        "first", {"role": "model", "parts": [{"text": "middle-1"}]},
        "second", {"role": "model", "parts": [{"text": "middle-2"}]}, "third",
    ],
    "typed_parts": [
        types.Part(text="first"), {"role": "model", "parts": [{"text": "middle"}]},
        types.Part(text="second"),
    ],
}
EXPECTED = {
    "one_content": [("user", ["first 图"]), ("model", ["middle"]), ("user", ["second 😀"])],
    "two_contents": [("user", ["first"]), ("model", ["middle-1"]),
                     ("user", ["second"]), ("model", ["middle-2"]), ("user", ["third"])],
    "typed_parts": [("user", ["first"]), ("model", ["middle"]), ("user", ["second"])],
}
CALL = {"candidates": [{"content": {"role": "model", "parts": [
    {"functionCall": {"name": "lookup", "args": {"query": "fixture"}}}]}, "finishReason": "STOP"}]}
FINAL = {"candidates": [{"content": {"role": "model", "parts": [{"text": "fixture"}]},
                        "finishReason": "STOP"}]}


def inputs(case, typed):
    return [types.Content.model_validate(item) if typed and isinstance(item, dict) and "parts" in item
            else item for item in CASES[case]]


def projection(contents):
    result = []
    for content in contents:
        parts = []
        for part in content["parts"]:
            if "text" in part:
                parts.append(part["text"])
            elif "functionCall" in part:
                parts.append("call:" + part["functionCall"]["name"])
            elif "functionResponse" in part:
                parts.append("response:" + part["functionResponse"]["name"])
            else:
                raise AssertionError("unexpected fixture part")
        result.append((content["role"], parts))
    return result


async def replay(case, typed, streamed, asynchronous, afc):
    requests = []
    calls = []

    def lookup(query: str) -> str:
        """Pure synthetic lookup, no external service or side effects."""
        calls.append(query)
        return "fictional:" + query

    def handler(request):
        assert request.url.host == "fixture.invalid"
        assert request.method == "POST"
        requests.append(json.loads(request.content))
        if len(requests) > (2 if afc else 1):
            raise AssertionError("unexpected retry")
        response = CALL if afc and len(requests) == 1 else FINAL
        if streamed:
            return httpx2.Response(200, headers={"content-type": "text/event-stream"},
                                   content="data: " + json.dumps(response) + "\n\n")
        return httpx2.Response(200, json=response)

    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler), trust_env=False) as a:
        with httpx2.Client(transport=httpx2.MockTransport(handler), trust_env=False) as s:
            with genai.Client(api_key="fictional", vertexai=False, http_options=types.HttpOptions(
                    base_url="https://fixture.invalid", httpx_client=s, httpx_async_client=a)) as client:
                kwargs = {"model": "gemini-fixture", "contents": inputs(case, typed)}
                if afc:
                    kwargs["config"] = types.GenerateContentConfig(tools=[lookup])
                if asynchronous:
                    async with client.aio as cli:
                        if streamed:
                            output = [x async for x in await cli.models.generate_content_stream(**kwargs)]
                        else:
                            output = [await cli.models.generate_content(**kwargs)]
                elif streamed:
                    output = list(client.models.generate_content_stream(**kwargs))
                else:
                    output = [client.models.generate_content(**kwargs)]
                assert output[-1].text == "fixture"
    assert calls == (["fixture"] if afc else [])
    assert len(requests) == (2 if afc else 1)
    first = projection(requests[0]["contents"])
    expected = EXPECTED[case]
    expected_contents = [{"role": role, "parts": [{"text": value} for value in parts]}
                         for role, parts in expected]
    def strict(value):
        return decode(json.dumps(value, ensure_ascii=False).encode("utf8"))
    first_receipt = compare(strict(expected_contents), strict(requests[0]["contents"]))
    assert first_receipt["matched"] == (first == expected)
    result = {"first_matches": first == expected, "first": first, "local_pure_calls": len(calls),
              "first_receipt": first_receipt}
    if afc:
        last = projection(requests[1]["contents"])
        tail = [("model", ["call:lookup"]), ("user", ["response:lookup"])]
        assert last[-2:] == tail
        result["continuation_matches"] = last == expected + tail
        result["continuation"] = last
        contract = {"contents": expected_contents, "append": [
            {"role": "model", "parts": [{"functionCall": {"name": "lookup",
                                                           "args": {"query": "fixture"}}}]},
            {"role": "user", "parts": [{"functionResponse": {"name": "lookup",
                                                               "response": {"result": "fictional:fixture"}}}]},
        ]}
        receipt = review(strict(contract), strict(requests[0]), strict(requests[1]))
        assert receipt["matched"] == (first == expected and last == expected + tail)
        result["continuation_receipt"] = receipt
        approval_bytes = json.dumps(contract, ensure_ascii=False).encode("utf8")
        manifest = capture(approval_bytes, hashlib.sha256(approval_bytes).hexdigest())
        compact = verify(manifest, strict(requests[0]), strict(requests[1]))
        assert compact == receipt
        result["compact_receipt"] = compact
    return result


async def main():
    results = {}
    for case in CASES:
        results[case] = {}
        for typed in (False, True):
            for afc in (False, True):
                mode = ("typed" if typed else "dict") + ("-afc" if afc else "-single")
                runs = {}
                for stream in (False, True):
                    for asynchronous in (False, True):
                        key = ("stream" if stream else "plain") + ("-async" if asynchronous else "-sync")
                        runs[key] = await replay(case, typed, stream, asynchronous, afc)
                results[case][mode] = runs
    return {"google_genai": genai.__version__, "httpx2": httpx2.__version__,
            "live_requests": 0, "invocations": 48, "cases": results}


if __name__ == "__main__":
    logging.getLogger("google_genai").setLevel(logging.ERROR)
    print(json.dumps(asyncio.run(main()), indent=2, ensure_ascii=False, sort_keys=True))
