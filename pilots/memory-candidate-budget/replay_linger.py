"""Read the exact audited Linger functions from a user-supplied public checkout."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

def main(root):
    folder=root/"apps/node-services/src/agent/agent-features/agent-memory"
    paths={"coordinator.ts":"340523acb2f80729626f4b6df26a786c27e2169c0bc471756fc31bc99f485fae",
           "sections.ts":"b1c0dc13e09a0803127c6f0ce01c6850714de1bd4e7251f6877ce45a447c8a0a"}
    for name,want in paths.items():
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=want:raise ValueError("exact audited source required")
    source=(folder/"coordinator.ts").read_text(encoding="utf8")
    names=["WINDOW_INPUT_SHARE","BYTES_PER_TOKEN","CONSTRAINED_BYTES_PER_TOKEN","CONSTRAINED_CONTEXT_WINDOW","MAX_INPUT_BYTES","MAX_MEMORY_BYTES","MIN_ADAPTIVE_INPUT_BYTES"]
    constants="\n".join(re.search(r"^const "+name+r" = .*;$",source,re.M).group(0) for name in names)
    selected=source[source.index("export interface MemoryBudget"):source.index("/**\n * Normalizes a consolidation input")]
    with TemporaryDirectory() as tmp:
        base=Path(tmp);(base/"selected.mts").write_text(constants+"\n"+selected.replace("function consolidationMemoryLimit","export function consolidationMemoryLimit",1),encoding="utf8")
        code="""import {memoryBudget,consolidationMemoryLimit} from './selected.mts';
import {applyMemoryEdits} from SOURCE_URI;
let b=memoryBudget(131072),out=[];
for(let n of [44183,49151,49152,49153,190000,200000]){
 let prior="## Prior\\n"+"x".repeat(n-9);if(Buffer.byteLength(prior)!==n)throw Error("fixture");
 let edited=applyMemoryEdits(prior,[{op:"add",heading:"Candidate",content:"界".repeat(2000)}]);
 let max=consolidationMemoryLimit(b.memory,prior);
 out.push({previous_bytes:n,limit:max,headroom:max-n,candidate_bytes:Buffer.byteLength(edited),fits:Buffer.byteLength(edited)<=max});
}
console.log(JSON.stringify({budget:b,adaptive:memoryBudget(131072,4096),cases:out},null,2));"""
        (base/"run.mjs").write_text(code.replace("SOURCE_URI",json.dumps((folder/"sections.ts").resolve().as_uri())),encoding="utf8")
        r=subprocess.run(["node",str(base/"run.mjs")],check=True,capture_output=True,timeout=20)
        result=json.loads(r.stdout)
        assert [x["fits"] for x in result["cases"]]==[False,False,False,True,True,False]
        print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":main(Path(sys.argv[1]))
