"""Replay actual Linger clipping and edits, then qualify destructive edits by visibility."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from visibility_receipt import review

PINS = {
    "coordinator.ts": "340523acb2f80729626f4b6df26a786c27e2169c0bc471756fc31bc99f485fae",
    "sections.ts": "b1c0dc13e09a0803127c6f0ce01c6850714de1bd4e7251f6877ce45a447c8a0a",
}


def main(root):
    folder = root / "apps/node-services/src/agent/agent-features/agent-memory"
    sources = {}
    for name, digest in PINS.items():
        raw = (folder / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("exact audited upstream source required")
        sources[name] = raw.decode("utf8")
    code = sources["coordinator.ts"]
    selected = code[code.index("function clipStringToBytes("):code.index("/**\n * Progressively clips a single history record")]
    selected = 'function bytes(value:string):number{return Buffer.byteLength(value,"utf8");}\n' + selected
    selected = selected.replace("function fitPreviousMemory(", "export function fitPreviousMemory(", 1)
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "clip.mts").write_text(selected, encoding="utf8")
        # Export only the pinned parser in a temporary copy to observe the
        # exact section boundaries used by actual applyMemoryEdits.
        sections = sources["sections.ts"].replace("function parse(markdown: string)", "export function parse(markdown: string)", 1)
        (base / "sections.mts").write_text(sections, encoding="utf8")
        runner = r'''
import {fitPreviousMemory} from "./clip.mts";
import {parse,applyMemoryEdits,memorySectionHeadings} from "./sections.mts";

const old="## Old\n\nAPPROVED-OLD-ONLY\n"+"界".repeat(1200)+"\n\n";
const recent="## Recent\n\nRECENT-CONTROL\n"+"r".repeat(30)+"\n";
const full=old+recent;
const single="## Single\n\n"+"x".repeat(2000)+"\nPRESERVE-TAIL\n";
const dup="## Duplicate\nfirst\n\n## Duplicate\nsecond\n\n"+recent;

function visibleExact(prior,visible,heading){
 const original=parse(prior).sections.filter(s=>s.heading===heading);
 const observed=parse(visible).sections.filter(s=>s.heading===heading);
 return original.length===1 && observed.length===1 &&
 JSON.stringify(original[0].lines)===JSON.stringify(observed[0].lines);
}
const cases=[
 ["full_old",full,20000,{op:"replace",heading:"Old",content:"revised"},"APPROVED-OLD-ONLY",true],
 ["hidden_old_replace",full,500,{op:"replace",heading:"Old",content:"revised"},"APPROVED-OLD-ONLY",false],
 ["hidden_old_delete",full,500,{op:"delete",heading:"Old",content:""},"APPROVED-OLD-ONLY",false],
 ["visible_recent",full,500,{op:"replace",heading:"Recent",content:"revised"},"RECENT-CONTROL",true],
 ["partial_single",single,300,{op:"replace",heading:"Single",content:"revised"},"PRESERVE-TAIL",false],
 ["new_add",full,500,{op:"add",heading:"New",content:"new"},"APPROVED-OLD-ONLY",true],
 ["duplicate_heading",dup,20000,{op:"replace",heading:"Duplicate",content:"revised"},"second",false],
];
const out=[], captures=[];
for(const [id,prior,budget,edit,marker,wanted] of cases){
 const shown=fitPreviousMemory({summary:"",memory:prior},budget);
 const fullRoster=memorySectionHeadings(prior);
 const visibleRoster=memorySectionHeadings(shown.memory);
 // Actual editing uses persisted memory, not the clipped preview.
 const result=applyMemoryEdits(prior,[edit]);
 const withinBudget=Buffer.byteLength(result,"utf8")<=49152;
 const make=(kind,memory)=>({schema:"cuetax.memory-visibility.v1",checkpoint_id:id,kind,complete:true,sections:parse(memory).sections});
 captures.push([make("prior",prior),make("visible",shown.memory),{schema:"cuetax.memory-visibility.v1",checkpoint_id:id,edits:[edit]}]);
 const guard=(edit.op==="add" ? !fullRoster.includes(edit.heading) :
 visibleExact(prior,shown.memory,edit.heading));
 if(guard!==wanted || !withinBudget)throw Error("fixture mismatch: "+id);
 out.push({case:id,preview_fits:Buffer.byteLength(JSON.stringify(shown))<=budget,
   heading_advertised:fullRoster.includes(edit.heading),
   heading_visible:visibleRoster.includes(edit.heading),
   protected_marker_visible:shown.memory.includes(marker),
   underlying_edit_accepted:withinBudget,marker_after_underlying_edit:result.includes(marker),
   complete_visibility_gate:guard,marker_after_gated_edit:(guard?result:prior).includes(marker)});
}
console.log(JSON.stringify({report:{cases:out,refused:out.filter(x=>!x.complete_visibility_gate).length},captures}));
'''
        (base / "run.mjs").write_text(runner, encoding="utf8")
        p = subprocess.run(["node", str(base / "run.mjs")], check=True,
                           capture_output=True, timeout=30)
        data = json.loads(p.stdout)
        report = data["report"]
        if len(report["cases"]) != len(data["captures"]):
            raise ValueError("native case coverage mismatch")
        for result, captured in zip(report["cases"], data["captures"]):
            if review(*captured)["matches"] != result["complete_visibility_gate"]:
                raise ValueError("independent structured receipt disagrees")
        print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
