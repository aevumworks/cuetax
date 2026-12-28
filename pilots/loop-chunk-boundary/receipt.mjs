import fs from 'node:fs';import path from 'node:path';import {createHash} from 'node:crypto';import {fileURLToPath} from 'node:url';
const sha=b=>createHash('sha256').update(b).digest('hex'),HEX=/^[0-9a-f]{64}$/;
const MAX=8*1024*1024;
export function review(contract,rows){
 if(!contract||typeof contract.text_sha256!=='string'||!HEX.test(contract.text_sha256)||typeof contract.detected!=='boolean'||typeof contract.final_in_code!=='boolean'||!Array.isArray(rows)||rows.length<2||rows.length>128)throw Error('invalid contract or observation roster');
 const seen=new Set(),layouts=new Set(),failures=[],outcomes=new Set();let valid=0;
 for(const r of rows){
  if(!r||typeof r.name!=='string'||!r.name||r.name.length>128||seen.has(r.name)||!Array.isArray(r.chunks)||r.chunks.length<1||r.chunks.length>100000||r.chunks.some(c=>typeof c!=='string'||!c.length)||typeof r.detected!=='boolean'||typeof r.final_in_code!=='boolean')throw Error('invalid or duplicate observation');
  seen.add(r.name);
  let units=0;for(const c of r.chunks){units+=c.length;if(units>MAX)throw Error('text budget');}
  const text=r.chunks.join('');
  if(!text.isWellFormed()||Buffer.byteLength(text,'utf8')>MAX||sha(text)!==contract.text_sha256){failures.push({name:r.name,reason:'different_text'});continue;}
  valid++;layouts.add(JSON.stringify(r.chunks.map(c=>c.length)));
  outcomes.add(JSON.stringify([r.detected,r.final_in_code]));
  if(r.detected!==contract.detected||r.final_in_code!==contract.final_in_code)failures.push({name:r.name,reason:'decision_or_final_state'});
 }
 if(layouts.size<2)failures.push({reason:'insufficient_distinct_partitions'});
 if(outcomes.size>1)failures.push({reason:'partition_dependent'});
 return {matched:!failures.length,checked:valid,distinct_partitions:layouts.size,distinct_outcomes:outcomes.size,failures};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{const [contract,observations,pin,...extra]=process.argv.slice(2);
  if(extra.length||!pin||!HEX.test(pin)||fs.statSync(contract).size>MAX||fs.statSync(observations).size>MAX)throw Error('invalid input budget');
  const c=fs.readFileSync(contract),o=fs.readFileSync(observations);
  if(c.length>MAX||o.length>MAX||sha(c)!==pin)throw Error('contract pin');
  const result=review(JSON.parse(c),JSON.parse(o));console.log(JSON.stringify(result,null,2));if(!result.matched)process.exitCode=1;
 }catch{console.error('Unavailable or malformed partition evidence.');process.exitCode=2;}
}
