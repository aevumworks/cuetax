"""Explicitly inline only approved top-level annotation-only reference uses."""
import argparse,copy,hashlib,json,re
from pathlib import Path
from schema_annotation_receipt import FIELDS,canonical,unique

# Restrict the dialect subset; no reference resolution or general merge.
ALLOWED={"type","properties","items","required","enum","description","title","default",
         "minimum","maximum","minLength","maxLength","minItems","maxItems","additionalProperties"}

def plain_definition(node):
    if not isinstance(node,dict) or set(node)-ALLOWED:
        raise ValueError("unsupported definition keywords")
    if node.get("type") not in ("string","integer","number","boolean","null","object","array"):
        raise ValueError("explicit simple type required")
    props=node.get("properties",{})
    if not isinstance(props,dict):raise ValueError("properties must be a mapping")
    for child in props.values():plain_definition(child)
    for key in ("items","additionalProperties"):
        if key in node and (key!="additionalProperties" or not isinstance(node[key],bool)):
            plain_definition(node[key])

def prepare(schema,plan):
    if not isinstance(schema,dict) or not isinstance(schema.get("properties"),dict) or not isinstance(schema.get("$defs"),dict):
        raise ValueError("local definitions and top-level properties required")
    if not isinstance(plan,dict) or not plan:raise ValueError("explicit annotation approval required")
    output=copy.deepcopy(schema)
    for name,annotations in plan.items():
        use=schema["properties"].get(name)
        if not isinstance(use,dict) or not isinstance(annotations,dict) or not annotations or set(annotations)-set(FIELDS):
            raise ValueError("approved annotation-only reference required")
        if set(use)!={"$ref"}|set(annotations):
            raise ValueError("unapproved or nonannotation siblings")
        if any(canonical(use[k])!=canonical(v) for k,v in annotations.items()):
            raise ValueError("approval differs from source")
        ref=use["$ref"]
        if not isinstance(ref,str) or not re.fullmatch(r"#/\$defs/[A-Za-z0-9_-]+",ref):
            raise ValueError("simple local definition reference required")
        definition=schema["$defs"].get(ref.rsplit("/",1)[1])
        plain_definition(definition)
        result=copy.deepcopy(definition)
        for k,v in annotations.items():result[k]=copy.deepcopy(v)
        output["properties"][name]=result
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("plan",type=Path)
    p.add_argument("--require-source-sha256",required=True);p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    def read(path,digest):
        with path.open("rb") as f:raw=f.read(1024*1024+1)
        if len(raw)>1024*1024 or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("approval pin")
        return json.loads(raw,object_pairs_hook=unique)
    try:result=prepare(read(a.source,a.require_source_sha256),read(a.plan,a.require_plan_sha256))
    except (ValueError,OSError,TypeError):p.exit(2,"annotation preparation unavailable\n")
    print(json.dumps(result,sort_keys=True,ensure_ascii=False));return 0
if __name__=="__main__":raise SystemExit(main())
