"""Conservative closed-object declaration check, not full JSON Schema validation."""
import argparse,json,hashlib
from pathlib import Path

def inspect_schema(schema):
    if type(schema) is not dict:raise ValueError("object schema document required")
    issues=[];objects=0;visited=set();refs=[]
    def walk(node,path):
        nonlocal objects
        visited.add(tuple(map(str,path)))
        if type(node) is bool:return
        if type(node) is not dict:raise ValueError("invalid schema node")
        t=node.get("type")
        if t=="object" or (type(t) is list and "object" in t) or any(k in node for k in ("properties","additionalProperties","patternProperties")):
            objects+=1
            fields=node.get("properties",{})
            if type(fields) is not dict:raise ValueError("invalid properties")
            ap=node.get("additionalProperties")
            if ap is not False:
                issues.append(dict(path=path,kind="typed_open" if type(ap) is dict else "open_or_unspecified"))
            required=node.get("required",[])
            if type(required) is not list or any(type(x) is not str for x in required) or len(set(required))!=len(required) or set(required)!=set(fields):
                issues.append(dict(path=path,kind="required_roster"))
            if node.get("patternProperties"):
                issues.append(dict(path=path,kind="pattern_properties"))
        for key in ("properties","$defs","definitions","patternProperties","dependentSchemas"):
            if key in node:
                if type(node[key]) is not dict:raise ValueError("invalid schema children")
                for name,child in sorted(node[key].items()):walk(child,path+[key,name])
        for key in ("items","additionalProperties","not","if","then","else","contains","propertyNames","unevaluatedProperties"):
            if key in node and type(node[key]) in (dict,bool):walk(node[key],path+[key])
        for key in ("allOf","anyOf","oneOf","prefixItems"):
            if key in node:
                if type(node[key]) is not list:raise ValueError("invalid branch roster")
                for i,child in enumerate(node[key]):walk(child,path+[key,i])
        if "$ref" in node:refs.append((path,node["$ref"]))
    walk(schema,[])
    for path,ref in refs:
        if ref=="#":
            target=()
        elif type(ref) is str and ref.startswith("#/") and "%" not in ref:
            target=tuple(p.replace("~1","/").replace("~0","~") for p in ref[2:].split("/"))
        else:
            issues.append(dict(path=path,kind="unsupported_reference"));continue
        if target not in visited:
            issues.append(dict(path=path,kind="unresolved_reference"))
    return dict(accepted=bool(objects) and not issues,object_nodes=objects,issues=issues)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("schema",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
    with a.schema.open("rb") as f:raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.sha256:raise ValueError("schema pin mismatch")
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise ValueError("duplicate schema member")
            out[k]=v
        return out
    r=inspect_schema(json.loads(raw,object_pairs_hook=unique));print(json.dumps(r));return int(not r["accepted"])
if __name__=="__main__":raise SystemExit(main())
