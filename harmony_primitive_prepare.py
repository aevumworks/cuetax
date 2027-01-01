"""Prepare only explicitly selected primitive union/reference display declarations."""
import argparse
from copy import deepcopy
from decimal import Decimal, DecimalException
import hashlib
import json
from pathlib import Path
import re

TYPES = frozenset(("string", "integer", "number", "boolean", "null"))
REF = re.compile(r"#/\$defs/[A-Za-z0-9_-]+")


def primitive_types(schema):
    if not isinstance(schema, dict):
        raise ValueError("plain primitive schema required")
    if set(schema) == {"type"}:
        value = schema["type"]
        types = [value] if isinstance(value, str) else value
        if (not isinstance(types, list) or not types or
                any(not isinstance(t, str) or t not in TYPES for t in types) or
                len(types) != len(set(types))):
            raise ValueError("unsupported primitive type roster")
        return types
    if set(schema) == {"anyOf"} and isinstance(schema["anyOf"], list) and schema["anyOf"]:
        out=[]
        for branch in schema["anyOf"]:
            if not isinstance(branch, dict) or set(branch) != {"type"} or not isinstance(branch["type"], str):
                raise ValueError("only unconstrained primitive branches are supported")
            out.extend(primitive_types(branch))
        return list(dict.fromkeys(out))
    raise ValueError("unrepresentable primitive schema")


def prepare(schema, names):
    """Return an independent display copy; retain original runtime validation."""
    if (not isinstance(schema, dict) or schema.get("type") != "object" or
            not isinstance(schema.get("properties"), dict) or
            schema.get("$schema", "https://json-schema.org/draft/2020-12/schema") != "https://json-schema.org/draft/2020-12/schema" or
            not isinstance(names, list) or not names or
            any(not isinstance(name, str) for name in names) or len(names)!=len(set(names))):
        raise ValueError("explicit object properties and selection required")
    out=deepcopy(schema)
    for name in names:
        prop=schema["properties"].get(name)
        if not isinstance(prop, dict):
            raise ValueError("selected property missing")
        if set(prop)=={"$ref"}:
            ref=prop["$ref"]
            if not isinstance(ref, str) or not REF.fullmatch(ref) or not isinstance(schema.get("$defs"),dict):
                raise ValueError("only direct local definition refs are supported")
            prop=schema["$defs"].get(ref.rsplit("/",1)[1])
        types=primitive_types(prop)
        # Harmony 0.0.8 renders scalar null as any, but a singleton
        # type array as null. The JSON Schema acceptance is identical.
        out["properties"][name]={"type": types[0] if len(types)==1 and types[0]!="null" else types}
    return out

def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError("duplicate JSON member")
        out[key]=value
    return out


def invalid_constant(value):
    raise ValueError("nonfinite JSON constant")


def encode_exact(value):
    """Preserve unselected JSON numeric values rather than rounding binary floats."""
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("nonfinite JSON number")
        return str(value)
    if isinstance(value, list):
        return "[" + ",".join(encode_exact(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ",".join(json.dumps(key, ensure_ascii=True) + ":" + encode_exact(value[key])
                             for key in sorted(value)) + "}"
    return json.dumps(value, ensure_ascii=True, allow_nan=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--require-source-sha256",required=True)
    p.add_argument("--property",action="append",required=True)
    a=p.parse_args()
    try:
        with a.source.open("rb") as stream:
            raw=stream.read(1024*1024+1)
        if len(raw)>1024*1024 or hashlib.sha256(raw).hexdigest()!=a.require_source_sha256:
            raise ValueError("approval pin")
        schema=json.loads(raw,object_pairs_hook=unique,parse_float=Decimal,parse_constant=invalid_constant)
        result=encode_exact(prepare(schema,a.property))
    except (ValueError,OSError,TypeError,RecursionError,DecimalException):
        p.exit(2,"Harmony primitive display preparation unavailable\n")
    print(result)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
