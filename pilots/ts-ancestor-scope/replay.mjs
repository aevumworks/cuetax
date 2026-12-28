import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import {fileURLToPath} from 'node:url';import {spawnSync} from 'node:child_process';import assert from 'node:assert/strict';import {capture,review} from './receipt.mjs';
const study=fileURLToPath(new URL('.',import.meta.url));
const root=fs.mkdtempSync(path.join(os.tmpdir(),'ts-ancestor-replay-'));
try{
 const home=path.join(root,'home'),app=path.join(home,'work','app');fs.mkdirSync(app,{recursive:true});
 fs.cpSync(fs.realpathSync(path.join(study,'node_modules')),path.join(app,'node_modules'),{recursive:true});
 fs.writeFileSync(path.join(app,'package.json'),'{"private":true,"type":"module"}\n');
 fs.writeFileSync(path.join(app,'a.ts'),'import OpenAI from "openai";\nnew OpenAI({apiKey:"synthetic-not-a-real-key",fetchOptions:{unrelated:"x"}});\n');
 fs.writeFileSync(path.join(app,'tsconfig.json'),JSON.stringify({compilerOptions:{target:"ES2022",module:"NodeNext",moduleResolution:"NodeNext",strict:true,noEmit:true,skipLibCheck:true,types:[]},files:["a.ts"]}));
 const tsc=path.join(app,'node_modules/typescript/bin/tsc');
 const tsVersion=JSON.parse(fs.readFileSync(path.join(app,'node_modules/typescript/package.json'))).version;sdkVersionCheck();
 function sdkVersionCheck(){assert.equal(JSON.parse(fs.readFileSync(path.join(app,'node_modules/openai/package.json'))).version,'7.82.1');assert.equal(tsVersion,'6.0.3');}
 const run=(args)=>spawnSync(process.execPath,[tsc,'-p','.','--pretty','false',...args],{cwd:app,encoding:'utf8',timeout:30000,maxBuffer:8*1024*1024});
 const inside=path.join(app,'node_modules/undici-types'),outside=path.join(home,'node_modules/undici-types');
 function add(dir,field){fs.mkdirSync(dir,{recursive:true});fs.writeFileSync(path.join(dir,'index.d.ts'),`export interface RequestInit { ${field}: string }\n`);}
 let approved=null,insideApproved=null;const rows=[];
 for(const mode of ['clean','inside','ancestor','both','wrong_ancestor']){
  fs.rmSync(inside,{recursive:true,force:true});fs.rmSync(outside,{recursive:true,force:true});
  if(mode==='inside'||mode==='both')add(inside,'unrelated');
  if(['ancestor','both','wrong_ancestor'].includes(mode))add(outside,mode==='wrong_ancestor'?'different':'unrelated');
  const compiled=run([]),listed=run(['--listFilesOnly']);assert.equal(listed.status,0);
  const manifest=capture(app,listed.stdout);
  if(mode==='clean')approved=manifest;if(mode==='inside')insideApproved=manifest;
  const baseline=mode==='both'?insideApproved:approved;
  const q=review(baseline,manifest);
  rows.push({mode,compile_exit:compiled.status,unknown_option:compiled.stdout.includes('TS2353'),outside_count:manifest.outside_count,declared_roster_match:q.matched});
 }
 assert.deepEqual(rows.map(r=>r.compile_exit===0),[false,true,true,true,false]);
 assert.deepEqual(rows.map(r=>r.outside_count),[0,0,1,1,1]);
 assert.equal(rows[0].declared_roster_match,true);assert.equal(rows[1].declared_roster_match,false);assert.ok(rows.slice(2).every(r=>!r.declared_roster_match));
 console.log(JSON.stringify({openai:'7.82.1',typescript:tsVersion,rows},null,2));
}finally{fs.rmSync(root,{recursive:true,force:true});}
