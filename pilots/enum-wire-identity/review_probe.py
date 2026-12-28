import json
import sys
from pathlib import Path
from receipt import review,key
def replay(data):
    assert data["sdk"]=="5.12.0" and data["jar_sha256"]=="aa2d2dd3d653553f4426b188ba13519e4c76b7b1f0e3374a591a3ce5a2363e00"
    assert data["model_called"] is False
    reports=[]
    for r in data["cases"]:
        c={"schema":"cuetax.enum-wire-identity.v1","mapping":r["canonical"]}
        row={"case":r["case"],"canonical":r["canonical"],"parsed":r["parsed"]}
        for label in ("baseline","option"):
            s=r[label+"_schema"]
            row[label]={"schema":s,"receipt":review(c,{"schema":s,"parsed":r["parsed"]})}
        # A known fixture canonical mapping, not automatic provider permission.
        wires=list(dict.fromkeys(key(x["wire"]) for x in r["canonical"]))
        explicit={"type":wires[0][0],"enum":[v for _,v in wires]}
        row["explicit"]={"schema":explicit,"receipt":review(c,{"schema":explicit,"parsed":r["parsed"]})}
        reports.append(row)
    return {"sdk":data["sdk"],"jar_sha256":data["jar_sha256"],"model_called":False,"cases":reports}
if __name__=="__main__":
    print(json.dumps(replay(json.loads(Path(sys.argv[1]).read_text())),indent=2,sort_keys=True))
