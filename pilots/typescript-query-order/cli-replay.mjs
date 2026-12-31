import {readFileSync,writeFileSync,mkdtempSync,rmSync} from "node:fs";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
const here=path.dirname(fileURLToPath(import.meta.url));
const captured=JSON.parse(readFileSync(path.join(here,"observed.json"),"utf8"));
const dir=mkdtempSync(path.join(tmpdir(),"query-order-"));
try{
  const a=path.join(dir,"plan.json"),b=path.join(dir,"received.json");
  const raw=Buffer.from(JSON.stringify(captured.plan)),pin=createHash("sha256").update(raw).digest("hex");
  writeFileSync(a,raw);const rows=captured.rows[0].observed;
  const bycase=new Map(rows.filter(r=>r.schedule==="warm").map(r=>[r.id,r.display]));
  const consistent=rows.map(r=>({...r,display:bycase.get(r.id)}));
  const controls=[["native",rows,1,pin],["consistent",consistent,0,pin],
    ["missing",consistent.slice(1),1,pin],["duplicate",[...consistent,consistent[0]],2,pin],
    ["bad-pin",rows,2,"0".repeat(64)],["wrong-version",[{...rows[0],version:"other"},...rows.slice(1)],2,pin]];
  const cases=controls.map(([name,observations,expected,h])=>{
    const received=JSON.stringify(observations);writeFileSync(b,received);
    const r=spawnSync(process.execPath,[path.join(here,"review.mjs"),a,b,h],{encoding:"utf8",timeout:10000});
    if(r.status!==expected||readFileSync(b,"utf8")!==received||!readFileSync(a).equals(raw))throw Error(name+" failed");
    const result=JSON.parse(r.stdout);
    return {name,exit:expected,different:result.differences?.map(x=>x.id)??null};
  });
  console.log(JSON.stringify({cases,inputs_unchanged:true},null,2));
}finally{rmSync(dir,{recursive:true,force:true});}
