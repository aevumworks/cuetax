import fs from 'node:fs/promises';import crypto from 'node:crypto';import {stripTypeScriptTypes} from 'node:module';import assert from 'node:assert/strict';import {estimate} from './receipt.mjs';
const source=await fs.readFile(process.argv[2],'utf8');const sha=crypto.createHash('sha256').update(source).digest('hex');assert.equal(sha,'f7e1ebfd8dcb651622bf4280bf83adb0d73a94a3de21e486a4a5a51c5dfee95a');
const start=source.indexOf('export const ASCII_TOKENS_PER_CHAR'),end=source.indexOf('/**\n * Calculates the token count');assert.ok(start>=0&&end>start);
const fragment=source.slice(start,end).replaceAll('export const ','const ').replace('export function estimateTokenCountSync','function estimateTokenCountSync');
const actual=new Function(stripTypeScriptTypes(fragment)+'\nreturn estimateTokenCountSync;')();
const cjk='你'.repeat(6000),emoji='🙂'.repeat(3000),ascii='a'.repeat(6000);
const fr=(response,parts)=>({functionResponse:{name:'tool',response,...(parts?{parts}:{})}});
const deep=fr('',[fr('',[fr('',[fr('',[{text:cjk}])])])]);
const cases=[['ascii_plain',[{text:ascii}]],['ascii_tool',[fr(ascii)]],['cjk_plain',[{text:cjk}]],['cjk_tool_string',[fr(cjk)]],['cjk_tool_object',[fr({output:cjk})]],['emoji_tool',[fr(emoji)]],['nested_text',[fr('',[{text:cjk}])]],['nested_over_depth',[deep]]];
const rows=[];
for(const [name,parts] of cases){
 let policy;
 try{policy=estimate(parts).estimated_tokens_floor;}catch{policy=null;}
 rows.push({name,pinned_sdk_estimate:actual(parts),declared_weighted_policy:policy});
}
assert.deepEqual(rows.map(x=>x.pinned_sdk_estimate),[1500,1501,9000,1501,1504,1501,9001,4]);
assert.deepEqual(rows.map(x=>x.declared_weighted_policy),[1500,1501,9000,9001,9004,9001,9001,null]);
console.log(JSON.stringify({source_sha256:sha,model_called:false,rows},null,2));
