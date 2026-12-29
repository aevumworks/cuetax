"""Close an explicitly approved, flat ASCII patterned-key map schema."""
import copy
PATTERNS={"^[a-z]+$","^[A-Z][0-9]{2}$","^tag_[0-9]+$"}
VALUES={"integer","string","boolean"}
def close_map(schema,pattern):
    if type(pattern) is not str or pattern not in PATTERNS:
        raise ValueError("only approved ASCII key patterns")
    if type(schema) is not dict or not set(schema)<={"type","patternProperties","propertyNames","additionalProperties"} or schema.get("type")!="object":
        raise ValueError("only flat patterned object")
    pp=schema.get("patternProperties")
    if type(pp) is not dict or set(pp)!={pattern} or type(pp[pattern]) is not dict or set(pp[pattern])!={"type"} or type(pp[pattern]["type"]) is not str or pp[pattern]["type"] not in VALUES:
        raise ValueError("one approved value type required")
    if "additionalProperties" in schema and schema["additionalProperties"] is not False:
        raise ValueError("cannot overwrite explicit open-map policy")
    names=schema.get("propertyNames",{})
    if type(names) is not dict or not set(names)<={"pattern","minLength","maxLength"}:
        raise ValueError("unsupported name constraints")
    if "pattern" in names and names["pattern"]!=pattern:
        raise ValueError("conflicting name pattern")
    for key in ("minLength","maxLength"):
        if key in names and (type(names[key]) is not int or not 0<=names[key]<=10000):
            raise ValueError("invalid name length")
    if names.get("minLength",0)>names.get("maxLength",10000):
        raise ValueError("impossible name length")
    out=copy.deepcopy(schema)
    out["propertyNames"]={**names,"pattern":pattern}
    out["additionalProperties"]=False
    return out
