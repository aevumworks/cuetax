import fs from 'node:fs';import path from 'node:path';import {createHash} from 'node:crypto';import {fileURLToPath} from 'node:url';
const LIMIT=8*1024*1024,MAX_UNITS=8*1024*1024,MAX_PARTS=10000;
const sha=b=>createHash('sha256').update(b).digest('hex');
function weighted(s){
 if(typeof s!=='string')throw Error('string required');
 let q=0;for(let i=0;i<s.length;i++)q+=s.charCodeAt(i)<=127?1:6;
 return q;
}
// Explicit default policy: one-quarter ASCII, 1.5 non-ASCII UTF-16 units.
// Text and serialized tool payloads are separately attributed; floor once.
export function estimate(parts){
 let units=0,text=0,tool=0,count=0;
 function add(s,kind){
  units+=s.length;if(units>MAX_UNITS)throw Error('unit budget');
  const q=weighted(s);if(kind==='text')text+=q;else tool+=q;
 }
 function visit(list,depth){
  if(depth>3||!Array.isArray(list))throw Error('unsupported nested depth');
  for(const p of list){
   if(++count>MAX_PARTS||!p||typeof p!=='object'||Array.isArray(p))throw Error('invalid or oversized parts');
   const keys=Object.keys(p);
   if(keys.length===1&&typeof p.text==='string'){add(p.text,'text');continue;}
   if(keys.length!==1||!p.functionResponse||typeof p.functionResponse!=='object'||Array.isArray(p.functionResponse))throw Error('unsupported part: text and functionResponse only');
   const fr=p.functionResponse;
   if(Object.keys(fr).some(k=>!['name','response','parts'].includes(k))||typeof fr.name!=='string')throw Error('unsupported function response shape');
   add(fr.name,'tool');
   if(Object.hasOwn(fr,'response')){
    if(fr.response===undefined)throw Error('undefined response');
    add(typeof fr.response==='string'?fr.response:JSON.stringify(fr.response),'tool');
   }
   if(Object.hasOwn(fr,'parts'))visit(fr.parts,depth+1);
  }
 }
 visit(parts,0);
 return {scope:'declared_weighted_utf16_text_and_tool_payload',parts:count,utf16_units:units,text_quarter_tokens:text,tool_quarter_tokens:tool,estimated_tokens_floor:Math.floor((text+tool)/4)};
}
export function review(raw,pin,limit){
 if(!Buffer.isBuffer(raw)||!raw.length||raw.length>LIMIT||typeof pin!=='string'||!/^([0-9a-f]{64})$/.test(pin)||sha(raw)!==pin||!Number.isSafeInteger(limit)||limit<0)throw Error('invalid pinned input or limit');
 const parts=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw)),result=estimate(parts);
 return {...result,input_sha256:pin,limit,matched:result.estimated_tokens_floor<=limit};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{const [file,pin,rawLimit,...rest]=process.argv.slice(2);if(rest.length||!rawLimit||!/^(0|[1-9][0-9]*)$/.test(rawLimit)||fs.statSync(file).size>LIMIT)throw Error('usage or budget');
 const report=review(fs.readFileSync(file),pin,Number(rawLimit));console.log(JSON.stringify(report,null,2));if(!report.matched)process.exitCode=1;
 }catch{console.error('Unsupported parts or unavailable pinned budget evidence.');process.exitCode=2;}
}
