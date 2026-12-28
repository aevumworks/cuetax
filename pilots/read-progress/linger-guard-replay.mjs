/* Pinned repeat tracker only; no Pi RPC, command execution or real agent. */
import fs from 'node:fs';
import crypto from 'node:crypto';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
const src=fs.readFileSync(process.argv[2],'utf8');
const digest=crypto.createHash('sha256').update(src).digest('hex');
if(digest!=='19fe7282acc4bd04b4f6314a3e168c28b472ce1da720c51b92e5fcfbd47fdecb')throw Error('source pin');
const start=src.indexOf('const REPEAT_LOOP_WARN_THRESHOLD'),end=src.indexOf('\nexport function createFailureLoopTracker()',start);
if(start<0||end<0)throw Error('tracker extent');
// Restricted to non-shell read and successful-result events; shell/UI failure
// helpers outside this slice cannot be invoked by these fixtures.
const Tracker=new Function('createHash',src.slice(start,end)+'\nreturn FailureLoopTracker;')(crypto.createHash);
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'read-guard-fixture-'));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
try{
 const data=Buffer.from(Array.from({length:256},(_,i)=>i));
 const source=path.join(dir,'source.bin'),contract=path.join(dir,'approved.json'),observed=path.join(dir,'observed.json');
 fs.writeFileSync(source,data);
 fs.writeFileSync(contract,JSON.stringify({source_sha256:hash(data),start:0,end:256,max_calls:8,max_zero_gain_streak:2}));
 const pin=hash(fs.readFileSync(contract));
 const cases=[
  ['whole',[[0,256]]],
  ['pages',Array.from({length:4},(_,i)=>[64*i,64])],
  ['byte_scan',Array.from({length:256},(_,i)=>[i,1])],
  ['same_page',Array.from({length:25},()=>[0,64])],
  ['overlap',[[0,128],[64,128],[128,128]]],
 ];
 const out=[];
 for(const [name,plan] of cases){
  const tracker=new Tracker();let allowed=0,blocked=0,warned=0;
  const reads=[];
  for(const [offset,length] of plan){
   const event={toolName:'read',input:{file:'fictional',offset,length}};
   if(tracker.beforeToolCall(event)?.block){blocked++;continue;}
   const fd=fs.openSync(source,'r');let bytes=Buffer.alloc(length);
   try{const n=fs.readSync(fd,bytes,0,length,offset);bytes=bytes.subarray(0,n);}finally{fs.closeSync(fd);}
   allowed++;reads.push({offset,length:bytes.length,sha256:hash(bytes)});
   if(tracker.onToolResult({...event,isError:false,content:[{type:'text',text:bytes.toString('hex')}]}))warned++;
  }
  fs.writeFileSync(observed,JSON.stringify({trace_complete:true,reads}));
  const result=spawnSync(process.env.PYTHON||'python',['-S','-B','pilots/read-progress/receipt.py',contract,source,observed,'--require-contract-sha256',pin],{encoding:'utf8'});
  const r=JSON.parse(result.stdout);
  out.push({case:name,allowed,blocked,warned,covered:r.covered_bytes,independent:r.status,first_violation:r.first_budget_violation_call});
 }
 const expect=[['whole',1,0,0,256,'matched',null],['pages',4,0,0,256,'matched',null],['byte_scan',256,0,0,256,'differs',9],['same_page',5,20,1,64,'differs',4],['overlap',3,0,0,256,'matched',null]];
 if(JSON.stringify(out.map(r=>Object.values(r)))!==JSON.stringify(expect))throw Error(JSON.stringify(out));
 console.log(JSON.stringify({source_sha256:digest,cases:out,pi_rpc:false,model_called:false}));
}finally{fs.rmSync(dir,{recursive:true,force:true});}
