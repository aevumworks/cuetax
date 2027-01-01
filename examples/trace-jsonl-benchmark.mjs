// Reproduce two fresh local process measurements on invented event streams.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import {performance} from "node:perf_hooks";
import {spawnSync} from "node:child_process";
import {fileURLToPath,pathToFileURL} from "node:url";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";

if(process.argv[2]==="--worker"){
  const [kind,source,file]=process.argv.slice(3);
  const m=await import(pathToFileURL(source));
  const t=performance.now();
  const r=kind==="json"?m.summarizeTrace(JSON.parse(fs.readFileSync(file,"utf8"))):
    m.summarizeTraceJsonl(file);
  console.log(JSON.stringify({max_rss_kib:process.resourceUsage().maxRSS,
    elapsed_ms:performance.now()-t,sha256:createHash("sha256").update(JSON.stringify(r)).digest("hex")}));
}else{
  if(process.argv.length!==3) throw Error("usage: node examples/trace-jsonl-benchmark.mjs /path/to/trusted-baseline/trace.mjs");
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"cuetax-trace-benchmark-"));
  try{
    const json=path.join(dir,"trace.json"),jsonl=path.join(dir,"trace.jsonl");
    const a=fs.openSync(json,"wx"),b=fs.openSync(jsonl,"wx");
    try{
      const header=JSON.stringify({initial:{"文档":"0".repeat(64)},required:["文档"]});
      fs.writeSync(a,header.slice(0,-1)+',"events":[');fs.writeSync(b,header+"\n");
      function append(event,i){
        const line=JSON.stringify(event);
        fs.writeSync(a,(i?",":"")+line);fs.writeSync(b,line+"\n");
      }
      for(let i=0;i<500000;i++)append({ms:i,type:"edit",path:"文档",hash:"1".repeat(64)},i);
      append({ms:500000,type:"first",status:"pass"},500000);
      append({ms:500001,type:"finish",status:"pass"},500001);fs.writeSync(a,"]}");
    }finally{fs.closeSync(a);fs.closeSync(b);}
    function run(kind,source,file){
      const r=spawnSync(process.execPath,[fileURLToPath(import.meta.url),"--worker",kind,source,file],{encoding:"utf8"});
      assert.equal(r.status,0,r.stderr);return JSON.parse(r.stdout);
    }
    const old=run("json",path.resolve(process.argv[2]),json);
    const streamed=run("jsonl",fileURLToPath(new URL("../trace.mjs",import.meta.url)),jsonl);
    assert.equal(old.sha256,streamed.sha256);
    console.log(JSON.stringify({events:500002,json_bytes:fs.statSync(json).size,
      jsonl_bytes:fs.statSync(jsonl).size,old,streamed},null,2));
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
}
