// Execute only the two pinned upstream writer functions, not the CLI or a model.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {stripTypeScriptTypes} from 'node:module';
const [file,caller,python='python']=process.argv.slice(2);
const dig=x=>crypto.createHash('sha256').update(x).digest('hex');
const source=await fs.readFile(file,'utf8'), call=await fs.readFile(caller,'utf8');
if(dig(source)!=='c65f862822101c44b99aa364b64c50b4793e581a626d582338ce1f20f9bc7f3b' ||
   dig(call)!=='46bfbcf888728dda6faafeb3aa0835b7d8c14b0f77aef9b54a0274cce8cbe045')throw Error('source pin');
const sliced=name=>{
  const start=source.indexOf('export '+name);
  if(start<0)throw Error('source function unavailable');
  return source.slice(start,source.indexOf('\n}',start)+2).replace(/^export /,'');
};
const block=call.match(/const \{ outputFile \} = await saveTruncatedToolOutput\([\s\S]*?\);/g);
if(block.length!==1||block[0].includes('getSessionId'))throw Error('caller shape');
const code=stripTypeScriptTypes(sliced('function sanitizeFilenamePart')+'\n'+sliced('async function saveTruncatedToolOutput'));
const writer=new Function('path','fsPromises','TOOL_OUTPUTS_DIR',code+'\nreturn saveTruncatedToolOutput;')(path,fs,'tool-outputs');
const root=await fs.mkdtemp(path.join(os.tmpdir(),'cue-retention-'));
const outputs=[{session:'A',generation:0,call:'c1'},{session:'B',generation:0,call:'c1'},{session:'A',generation:1,call:'c1'}];
const body=['A','B','C'].map(x=>x.repeat(170000));
const contract={schema:'cuetax.tool-output-retention.v1',outputs:outputs.map((x,i)=>({...x,bytes:Buffer.byteLength(body[i]),sha256:dig(body[i])}))};
const approved=Buffer.from(JSON.stringify(contract)),p=path.join(root,'approved.json'),o=path.join(root,'observed.json');
await fs.writeFile(p,approved);
const entries=[];
try {
 for(const mode of ['shared_counter','session_only','generation_scoped']){
  const tmp=path.join(root,mode);await fs.mkdir(tmp);
  const refs=[];
  for(let i=0;i<outputs.length;i++){
   const x=outputs[i];const args=[body[i],'run_shell_command',mode==='generation_scoped'?x.generation+'_1':1,tmp];
   if(mode!=='shared_counter')args.push(x.session);
   const {outputFile}=await writer(...args);
   refs.push({...x,path:path.relative(tmp,outputFile).split(path.sep).join('/')});
  }
  await fs.writeFile(o,JSON.stringify({schema:contract.schema,outputs:refs}));
  const r=spawnSync(python,['-S','-B',path.join(import.meta.dirname,'review.py'),tmp,p,o,'--require-approved-sha256',dig(approved)],{encoding:'utf8'});
  if(r.status!==Number(mode!=='generation_scoped'))throw Error(r.stderr||r.stdout);
  const verdict=JSON.parse(r.stdout);
  const receiver=[];
  for(let i=0;i<refs.length;i++){
   const content=await fs.readFile(path.join(tmp,refs[i].path));
   if(dig(content)!==contract.outputs[i].sha256)receiver.push(i);
  }
  if(JSON.stringify(receiver)!==JSON.stringify(verdict.rejected.map(x=>x.approved_ordinal)))
   throw Error('synthetic writer vs reader disagreement: '+JSON.stringify({mode,receiver,rejected:verdict.rejected}));
  entries.push({mode,unique_paths:new Set(refs.map(x=>x.path)).size,rejected:verdict.rejected});
 }
 if(JSON.stringify(entries.map(x=>x.rejected.map(y=>y.approved_ordinal)))!==JSON.stringify([[0,1],[0],[]]))throw Error('unexpected selection: '+JSON.stringify(entries));
 console.log(JSON.stringify({source_pinned:true,actual_writer_executed:true,model_called:false,entries},null,2));
}finally{await fs.rm(root,{recursive:true,force:true});}
