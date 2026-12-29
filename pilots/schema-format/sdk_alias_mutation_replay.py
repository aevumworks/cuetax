"""Actual OpenAI SDK/Pydantic alias mutation delivery with offline HTTP capture."""
import hashlib
import json
from typing import Optional

import httpx2
import openai
import pydantic
from openai._models import construct_type
from openai.types.responses import ResponseFormatTextJSONSchemaConfig as Format

from tool_argument_gate import decode, review

# Both schemas are structurally valid fictional configurations; they differ
# only at one property-type declaration.
def schema(kind):
    return {"type": "object", "properties": {"count": {"type": kind}},
            "required": ["count"], "additionalProperties": False}


def original():
    return {"name": "fixture", "type": "json_schema", "description": "fictional",
            "schema": schema("integer")}


def raw(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


APPROVED = {**original(), "schema": schema("string")}
SHAPE = raw({"type": "object", "properties": {
    "name": {"type": "string"}, "type": {"type": "string"},
    "description": {"type": "string"}, "schema": {"type": "object"}},
    "required": ["name", "type", "description", "schema"],
    "additionalProperties": False})
PIN = hashlib.sha256(SHAPE).hexdigest()


def validate(data):
    method = getattr(Format, "model_validate", None)
    return method(data) if method is not None else Format.parse_obj(data)


def mutate(model, by_copy):
    update = {"schema_": schema("string")}
    if not by_copy:
        model.schema_ = update["schema_"]
        return model
    method = getattr(model, "model_copy", None)
    return method(update=update, deep=True) if method is not None else model.copy(update=update, deep=True)


def run():
    rows = []
    major = pydantic.VERSION.split(".")[0]
    for mode, build, by_copy in (
        ("direct_type", lambda: construct_type(type_=Format, value=original()), False),
        ("direct_construct", lambda: Format.construct(**original()), False),
        ("direct_copy", lambda: Format.construct(**original()), True),
        ("optional_type", lambda: construct_type(type_=Optional[Format], value=original()), False),
        ("validated", lambda: validate(original()), False),
        ("validated_copy", lambda: validate(original()), True),
    ):
        model = mutate(build(), by_copy)
        if model.schema_ != APPROVED["schema"]:
            raise ValueError("fixture mutation itself differs")
        emitted = model.to_json(indent=None).encode()
        dictionary = model.to_dict()
        # Independently approved representation stays fixed; never derive
        # expected schema from the post-mutation object serialization.
        serialized = review(SHAPE, raw(APPROVED), emitted, PIN)
        captured = []
        def handle(req):
            if req.url.host != "fixture.invalid" or req.url.path != "/v1/responses":
                raise ValueError("unexpected fictional request")
            body = decode(req.content)
            captured.append(body["text"]["format"])
            # Mock stops at serialization; no provider behavior inferred.
            return httpx2.Response(400, json={"error": {"message": "fictional stopped"}})
        with openai.OpenAI(api_key="offline-fixture", base_url="https://fixture.invalid/v1",
                           max_retries=0, http_client=httpx2.Client(
                               transport=httpx2.MockTransport(handle), trust_env=False)) as client:
            try:
                client.responses.create(model="fictional", input="fixture", text={"format": dictionary})
            except openai.BadRequestError:
                pass
            else:
                raise ValueError("fictional transport should stop")
        if len(captured) != 1:
            raise ValueError("one observed request required")
        wire = review(SHAPE, raw(APPROVED), raw(captured[0]), PIN)
        # A duplicate can disappear silently once materialized as an ordinary dict.
        try:
            decode(emitted)
        except ValueError:
            unique_json = False
        else:
            unique_json = True
        expected = mode in {"optional_type", "validated", "validated_copy"}
        if (serialized["matched"] != expected or wire["matched"] != expected
                or unique_json != (major == "1" or expected)
                or wire["parsed_valid"] is not True
                or (captured[0]["schema"] == APPROVED["schema"]) != expected):
            raise ValueError("native receiver fixture differs: " + mode)
        rows.append({"mode": mode, "model_mutation_matches": True,
                     "unique_serialized_json": unique_json,
                     "serialized_intent_matches": serialized["matched"],
                     "wire_shape_valid": wire["parsed_valid"],
                     "wire_intent_matches": wire["matched"],
                     "wire_differences": wire["differences"],
                     "wire_schema_type": captured[0]["schema"]["properties"]["count"]["type"],
                     "mock_requests": len(captured)})
    return {"sdk": openai.__version__, "pydantic": pydantic.VERSION,
            "httpx2": httpx2.__version__, "rows": rows}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
