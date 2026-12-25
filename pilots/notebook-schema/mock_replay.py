"""Offline SDK request-capture replay; no model, credentials, or external video."""
import asyncio
from contextlib import ExitStack
from importlib import import_module
from importlib.metadata import version
import json
from unittest.mock import patch

from google import genai
from google.genai import types


def video_blocks(value):
    if isinstance(value, dict):
        if value.get("type") == "video":
            yield value
        for v in value.values():
            yield from video_blocks(v)
    elif isinstance(value, list):
        for item in value:
            yield from video_blocks(item)


def replay():
    sdk_version = version("google-genai")
    tested_versions = {"2.9.0", "2.11.0", "2.17.0", "2.18.0", "2.34.0", "3.0.0", "3.12.0"}
    if sdk_version not in tested_versions:
        raise ValueError("choose one of the seven explicitly tested SDK versions")
    transport_name = "httpx2" if sdk_version.startswith("3.") else "httpx"
    http = import_module(transport_name)
    result = []
    for name, extra in (
        ("plain", {}), ("direct", {"fps": 2}),
        ("nested", {"processing": {"type": "static", "fps": 2}}),
        ("legacy_top_level", {}),
    ):
        bodies = []

        def handler(req):
            if req.url.host != "example.invalid":
                raise AssertionError("unexpected mock host")
            bodies.append(json.loads(req.content))
            # Always fail locally; the response must not be interpreted as
            # evidence about Google's actual backend behavior.
            return http.Response(400, json={"error": {
                "code": 400, "message": "offline control", "status": "INVALID_ARGUMENT"}})

        def blocked(*args, **kwargs):
            raise AssertionError("network forbidden in this replay")

        with ExitStack() as stack:
            for attr in ("socket.socket.connect", "socket.socket.connect_ex",
                         "socket.getaddrinfo"):
                stack.enter_context(patch(attr, side_effect=blocked))
            mock = stack.enter_context(http.Client(transport=http.MockTransport(handler),
                                                   trust_env=False))
            amock = http.AsyncClient(transport=http.MockTransport(handler), trust_env=False)
            client = genai.Client(vertexai=False, api_key="offline-placeholder", http_options=types.HttpOptions(
                httpx_client=mock, httpx_async_client=amock, base_url="https://example.invalid"))
            try:
                kwargs = {"model": "fictional", "input": [
                    {"type": "video", "uri": "https://example.invalid/fictional.mp4", **extra},
                    {"type": "text", "text": "test"}]}
                if name == "legacy_top_level":
                    kwargs["video_metadata"] = {"fps": 2}
                try:
                    client.interactions.create(**kwargs)
                except TypeError as exc:
                    if bodies or name != "legacy_top_level" or "video_metadata" not in str(exc):
                        raise
                    result.append({"case": name, "outcome": "rejected_before_mock"})
                except Exception as exc:
                    if len(bodies) != 1 or "offline control" not in str(exc):
                        raise
                    selected = list(video_blocks(bodies[0]))
                    if len(selected) != 1:
                        raise AssertionError("expected one serialized video block")
                    video = selected[0]
                    result.append({"case": name, "outcome": "reached_mock",
                                   "direct_fps": video.get("fps"),
                                   "processing": video.get("processing")})
                else:
                    raise AssertionError("mock response should not succeed")
            finally:
                client.close()
                asyncio.run(amock.aclose())
    expected_direct = 2 if sdk_version.startswith("3.") else None
    expected_processing = ({"type": "static", "fps": 2.0}
                           if sdk_version in {"2.18.0", "2.34.0", "3.0.0", "3.12.0"} else None)
    expected = [
        {"case": "plain", "outcome": "reached_mock", "direct_fps": None, "processing": None},
        {"case": "direct", "outcome": "reached_mock", "direct_fps": expected_direct, "processing": None},
        {"case": "nested", "outcome": "reached_mock", "direct_fps": None, "processing": expected_processing},
        {"case": "legacy_top_level", "outcome": "rejected_before_mock"},
    ]
    if result != expected:
        raise AssertionError("observed request shape differs from the recorded version control")
    return {"sdk": sdk_version, "transport": transport_name,
            "transport_version": version(transport_name), "cases": result}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
