// Structural budget only: a request item is not a token or semantic memory.
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const integer=(x)=>Number.isSafeInteger(x)&&x>=0;
export function review(contract,row) {
 if(!contract||!integer(contract.turns)||contract.turns<1||contract.turns>10000||
   !integer(contract.maximumItems)||!integer(contract.everyTurns)||contract.everyTurns<1)
   throw new Error('invalid contract');
 const {turns,maximumItems,everyTurns}=contract;
 if(!row||!Array.isArray(row.modelInput)||row.modelInput.length!==turns||
   !row.modelInput.every(integer)||!Array.isArray(row.compacted)||!row.compacted.every((x,i)=>integer(x)&&x>0&&x<=turns&&(i===0||x>row.compacted[i-1])))
   throw new Error('invalid observed turn roster');
 if(!Array.isArray(row.visibleUsers)||row.visibleUsers.length!==turns||!row.visibleUsers.every((x,i)=>integer(x)&&x<=row.modelInput[i]))
   throw new Error('invalid visible item roster');
 const expected=Array.from({length:Math.floor(turns/everyTurns)},(_,i)=>(i+1)*everyTurns);
 const overBudget=row.modelInput.map((x,i)=>[x,i+1]).filter(([x])=>x>maximumItems).map(([,i])=>i);
 const missing=expected.filter(x=>!row.compacted.includes(x));
 const extra=row.compacted.filter(x=>!expected.includes(x));
 const total=row.modelInput.reduce((a,b)=>a+b,0);
 if(!Number.isSafeInteger(total))throw new Error('count overflow');
 return {matched:!overBudget.length&&!missing.length&&!extra.length,overBudget,missing,extra,
  totalItems:total,peakItems:Math.max(...row.modelInput),lastVisibleUsers:row.visibleUsers.at(-1)};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 try{
  const [contractPath,observedPath]=process.argv.slice(2);
  if(!contractPath||!observedPath)throw Error('usage: receipt.mjs contract.json observed.jsonl');
  for(const p of [contractPath,observedPath])if(fs.statSync(p).size>1<<20)throw Error('budget');
  const contract=JSON.parse(fs.readFileSync(contractPath,'utf8'));
  const rows=fs.readFileSync(observedPath,'utf8').trim().split('\n').map(x=>JSON.parse(x));
  if(rows.length>128)throw Error('case budget');
  const result=rows.map(row=>({version:row.version,mode:row.mode,retain:row.retain,...review(contract,row)}));
  console.log(JSON.stringify(result,null,2));
  process.exitCode=result.every(x=>x.matched)?0:1;
 }catch(e){console.error(String(e.message));process.exitCode=2;}
}
