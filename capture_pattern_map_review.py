"""Native Pydantic test capture for explicitly selected flat policies."""
from typing import Annotated
import argparse,json
import pydantic as p
from pattern_map_review import read,decode,sha,roster
from pattern_map_schema import close_map
def capture(raw,mode):
    rows=[]
    for r in roster(decode(raw)["cases"]).values():
        params={"pattern":r["pattern"]}
        for n in ("min_length","max_length"):
            if r[n] is not None:params[n]=r[n]
        ty={"integer":p.StrictInt,"string":p.StrictStr,"boolean":p.StrictBool}[r["value_type"]]
        schema=p.TypeAdapter(dict[Annotated[str,p.Field(**params)],ty]).json_schema()
        if mode=="closed":schema=close_map(schema,r["pattern"])
        rows.append({"id":r["id"],"result":schema})
    return {"schema":"pattern-map-capture-v1","plan_sha256":sha(raw),"cases":rows}
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("plan");parser.add_argument("mode",choices=("generated","closed"));a=parser.parse_args()
    print(json.dumps(capture(read(a.plan),a.mode),sort_keys=True,indent=2))
