/** Compare repeated matcher outcomes to independently declared case truth. */
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
export function review(approved,observed) {
  if(!Array.isArray(approved)||!Array.isArray(observed)||approved.length<1||approved.length>100000||observed.length>100000)throw Error("bounded case arrays required");
  const plan=new Map(),seen=new Map(),mismatch=[],extra=[];
  for(const r of approved){
    if(!r||typeof r.id!=="string"||!r.id||typeof r.matches!=="boolean"||plan.has(r.id))throw Error("unique approved case IDs and Boolean truth required");
    plan.set(r.id,r.matches);
  }
  for(let i=0;i<observed.length;i++){
    const r=observed[i];
    if(!r||typeof r.id!=="string"||typeof r.matches!=="boolean")throw Error("observed case ID and Boolean required");
    if(!plan.has(r.id))extra.push(i);
    else if(plan.get(r.id)!==r.matches)mismatch.push(i);
    const prior=seen.get(r.id)||new Set();prior.add(r.matches);seen.set(r.id,prior);
  }
  const missing=[...plan.keys()].filter(id=>!seen.has(id));
  const inconsistent=[...seen].filter(([,truth])=>truth.size>1).map(([id])=>id);
  return {matches:!mismatch.length&&!extra.length&&!missing.length&&!inconsistent.length,
    observations:observed.length,mismatch_indices:mismatch,unexpected_indices:extra,missing_ids:missing,inconsistent_ids:inconsistent};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    if(process.argv.length!==3)throw Error("usage: node matcher_repeat_receipt.mjs input.json");
    const {approved,observed}=JSON.parse(readFileSync(process.argv[2],"utf8"));
    const r=review(approved,observed);console.log(JSON.stringify(r,null,2));process.exitCode=r.matches?0:1;
  }catch(e){console.log(JSON.stringify({error:String(e.message)}));process.exitCode=2;}
}
