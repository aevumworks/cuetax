import {createHash} from "node:crypto";
import {createRequire} from "node:module";
import {pathToFileURL} from "node:url";
import path from "node:path";
import {review} from "./receipt.mjs";
const resolve=createRequire(process.argv[2]?path.join(path.resolve(process.argv[2]),"package.json"):import.meta.url);
const {API}=await import(pathToFileURL(resolve.resolve("typescript/sync")).href);
const {version}=resolve("typescript/package.json");
const samples=[
 ["one-literal",'[1 as 1].map(v => { switch (v) { case 1: return "done"; } })'],
 ["two-literals",'(["draft","ready"] as ("draft"|"ready")[]).map(v => { switch(v) {case "draft": return 1; case "ready": return 2;} })'],
 ["partial-control",'(["draft","ready"] as ("draft"|"ready")[]).map(v => { switch(v) {case "draft": return 1;} })'],
 ["return-control",'[1].map(v => { return v+1; })'],
 ["boolean-exhaustive",'([true,false] as boolean[]).map(v => { switch(v) {case true:return 2;case false:return 3;} })'],
];
const schedules=["cold","warm","diagnostics"];
const sha=text=>createHash("sha256").update(text).digest("hex");
const plan={version,cases:samples.map(([id,source])=>({id,source_sha256:sha(source)})),schedules};
const rows=[];
for(let repeat=0;repeat<2;repeat++){
  const observed=[];
  for(const [id,source] of samples) for(const schedule of schedules){
    const api=new API();
    try{
      const snapshot=api.createSnapshot({openFiles:["a.ts"],fileSystem:{kind:"layer",files:{"a.ts":source}}});
      try{
        const {program,checker}=snapshot.getProjects()[0];
        const arrow=program.getSourceFile("a.ts").statements[0].expression.arguments[0];
        if(schedule==="warm")checker.getTypeAtLocation(arrow);
        if(schedule==="diagnostics")program.getSemanticDiagnostics();
        const display=checker.typeToString(checker.getReturnTypeOfSignature(checker.getSignatureFromDeclaration(arrow)));
        observed.push({id,version,source_sha256:sha(source),schedule,display});
      }finally{snapshot[Symbol.dispose]();}
    }finally{api[Symbol.dispose]();}
  }
  rows.push({repeat,observed,receipt:review(plan,observed)});
}
if(JSON.stringify(rows[0].observed)!==JSON.stringify(rows[1].observed))throw Error("native repeat drift");
console.log(JSON.stringify({plan,rows},null,2));
