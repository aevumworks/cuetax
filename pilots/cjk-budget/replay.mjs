// Actual pinned synchronous estimator, text-only; no provider or model.
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {stripTypeScriptTypes} from 'node:module';
const [file,python='python']=process.argv.slice(2);
const source=await fs.readFile(file,'utf8');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
if(sha(source)!=='f7e1ebfd8dcb651622bf4280bf83adb0d73a94a3de21e486a4a5a51c5dfee95a')throw Error('source pin');
const start=source.indexOf('export const ASCII_TOKENS_PER_CHAR'),end=source.indexOf('/**\n * Calculates the token count');
if(start<0||end<start)throw Error('source extent');
const fragment=source.slice(start,end).replaceAll('export const ','const ').replace('export function estimateTokenCountSync','function estimateTokenCountSync');
const make=s=>new Function(stripTypeScriptTypes(s)+'\nreturn estimateTokenCountSync;')();
const actual=make(fragment);
const shortcut='  if (text.length > MAX_CHARS_FOR_FULL_HEURISTIC) {\n    return text.length / charsPerToken;\n  }\n';
if(fragment.split(shortcut).length!==2)throw Error('shortcut shape');
const candidate=make(fragment.replace(shortcut,''));
const dir=await fs.mkdtemp(path.join(os.tmpdir(),'cue-cjk-'));
try{
 const cases=[];
 for(const [name,text] of [['ascii100001','a'.repeat(100001)],['cjk99999','你'.repeat(99999)],['cjk100000','你'.repeat(100000)],['cjk100001','你'.repeat(100001)],['mixed100004','abc你'.repeat(25001)],['emoji100002','🙂'.repeat(50001)],['cjk200000','你'.repeat(200000)]]){
  const b=Buffer.from(text),p=path.join(dir,'source.txt');await fs.writeFile(p,b);
  // Independently count UTF-16 units, not an actual model tokenizer.
  const u=Buffer.from(text,'utf16le');let q=0;for(let i=0;i<u.length;i+=2)q+=u.readUInt16LE(i)<128?1:6;
  const expected=Math.floor(q/4);
  const output=spawnSync(python,['-S','-B',path.join(import.meta.dirname,'text_budget.py'),p,'--require-source-sha256',sha(b),'--limit',String(expected)],{encoding:'utf8'});
  if(output.status!==0||JSON.parse(output.stdout).estimated_tokens_floor!==expected)throw Error('independent text budget mismatch');
  const split=[{text:text.slice(0,50000)},{text:text.slice(50000,100000)},{text:text.slice(100000)}];
  const old=actual([{text}]),oldSplit=actual(split),fixed=candidate([{text}]),fixedSplit=candidate(split);
  if(fixed!==expected||fixedSplit!==expected)throw Error('candidate mismatch');
  cases.push({name,utf16_units:text.length,expected,actual_single:old,actual_split:oldSplit,candidate_single:fixed,candidate_split:fixedSplit});
 }
 console.log(JSON.stringify({source_pinned:true,model_called:false,cases},null,2));
}finally{await fs.rm(dir,{recursive:true,force:true});}
