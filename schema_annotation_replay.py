"""Actual local Gemini SDK schema conversion; no client or API call."""
import json
from schema_annotation_receipt import review

def replay():
    from google.genai import types,__version__
    rows=[]
    for kind,default,extra in (
        ("string","",{}),("boolean",False,{}),("integer",0,{}),("number",1.5,{}),
        ("object",{"city":"A"},{"properties":{"city":types.JSONSchema(type="string")}}),
        ("array",[1,2],{"items":types.JSONSchema(type="integer")})
    ):
        plan={name:{"description":name+" description","title":name+" title","default":default}
              for name in ("home","work","inline")}
        plan["inherited"]={"description":"shared description"}
        definition=types.JSONSchema(type=kind,description="shared description",**extra)
        props={name:types.JSONSchema(ref="#/$defs/Shared",**plan[name]) for name in ("home","work")}
        props["inline"]=types.JSONSchema(type=kind,**extra,**plan["inline"])
        props["inherited"]=types.JSONSchema(ref="#/$defs/Shared")
        schema=types.JSONSchema(type="object",properties=props,defs={"Shared":definition})
        output=types.Schema.from_json_schema(json_schema=schema).model_dump(exclude_none=True,mode="json")
        result=review(plan,output)
        rows.append({"kind":kind,"plan":plan,"converted":output,"different":result["different"]})
    return {"sdk":__version__,"cases":rows}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,separators=(",",":")))
