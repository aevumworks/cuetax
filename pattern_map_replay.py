"""Compare actual Pydantic validation to generated and explicitly closed schemas."""
import itertools,json,re
from typing import Annotated
from importlib.metadata import version
import pydantic as p
from jsonschema import Draft202012Validator
from pattern_map_schema import close_map,PATTERNS

KEYS=["abc","a","abcd","ABC","A12","Z99","tag_1","tag_123","tag_","123","","extra"]
VALUES=[1,-1,True,"word",None,[],{}]
TYPES=[("integer",p.StrictInt,int),("string",p.StrictStr,str),("boolean",p.StrictBool,bool)]

def replay():
    result={"pydantic":p.__version__,"jsonschema":version("jsonschema"),"cases":0,"runtime_mismatch":0,"generated_mismatch":0,"generated_false_accept":0,"closed_mismatch":0}
    for pattern,(name,typ,pytype),length in itertools.product(sorted(PATTERNS),TYPES,(None,(2,4))):
        extras={} if length is None else {"min_length":length[0],"max_length":length[1]}
        ta=p.TypeAdapter(dict[Annotated[str,p.Field(pattern=pattern,**extras)],typ])
        generated=ta.json_schema()
        repaired=close_map(generated,pattern)
        Draft202012Validator.check_schema(generated)
        Draft202012Validator.check_schema(repaired)
        oracle=lambda obj:all(re.search(pattern,k) is not None and (length is None or length[0]<=len(k)<=length[1]) and type(v) is pytype for k,v in obj.items())
        native=Draft202012Validator(generated);closed=Draft202012Validator(repaired)
        cases=[{}]+[{k:v} for k,v in itertools.product(KEYS,VALUES)]+[{a:1,b:True} for a,b in itertools.permutations(KEYS,2)]
        for obj in cases:
            wanted=oracle(obj)
            try:ta.validate_python(obj);observed=True
            except p.ValidationError:observed=False
            original=native.is_valid(obj);fixed=closed.is_valid(obj)
            result["cases"]+=1
            result["runtime_mismatch"]+=observed!=wanted
            result["generated_mismatch"]+=original!=wanted
            result["generated_false_accept"]+=original and not wanted
            result["closed_mismatch"]+=fixed!=wanted
    return result

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
