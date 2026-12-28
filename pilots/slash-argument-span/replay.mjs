// Isolated actual parser from the pinned public source; no shell execution.
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {stripTypeScriptTypes} from 'node:module';
const [file,python='python']=process.argv.slice(2);
const source=await fs.readFile(file,'utf8');
const sha=b=>createHash('sha256').update(b).digest('hex');
if(sha(source)!=='a5d1670feb488e53f6b0bffea6ea216156e4fc4576e73b0f8b7034ad88ce5f6a')throw Error('source pin');
const fragment=source.slice(source.indexOf('export const parseSlashCommand')).replace('export const parseSlashCommand','const parseSlashCommand');
const make=s=>new Function(stripTypeScriptTypes(s)+'\nreturn parseSlashCommand;')();
const actual=make(fragment);
const candidate=make(fragment.replace('const parts = trimmed.substring(1).trim().split(/\\s+/);',
  'const body=trimmed.substring(1).trim(); const parts=body.split(/\\s+/); const tokens=Array.from(body.matchAll(/\\S+/g)); const rawArgs=i=>body.slice(tokens[i]?.index??body.length);')
  .replace("parts.slice(pathIndex).join(' ')","rawArgs(pathIndex)")
  .replace("parts.slice(pathIndex - 1).join(' ')","rawArgs(pathIndex-1)"));
const commands=[
 {name:'review',altNames:['r'],action:true},
 {name:'memory',altNames:['mem'],action:true,subCommands:[{name:'show',altNames:['s'],takesArgs:false,action:true},{name:'add',action:true}]},
 {name:'r',action:true},
];
const checks=[
 ['plain','/review hello','hello',['review']],
 ['python','/review def f():\n    return 7','def f():\n    return 7',['review']],
 ['quoted','/review "A  B"','"A  B"',['review']],
 ['crlf','/review line1\r\n\tline2','line1\r\n\tline2',['review']],
 ['unicode','/review 鹈鹕\t  自行车','鹈鹕\t  自行车',['review']],
 ['nbsp','/review a\u00a0b','a\u00a0b',['review']],
 ['nested','/mem add x  y','x  y',['memory','add']],
 ['backtrack','/memory s x\n  y','s x\n  y',['memory']],
 ['exact-before-alias','/r a  b','a  b',['r']],
 ['no-args','/memory show   ','',['memory','show']],
 ['outer-space','  /review   x  y  ','x  y',['review']],
 ['alias-path','/mem add z','z',['memory','add']],
 ['literal-placeholder','/review {{args}}  !{fictional}','{{args}}  !{fictional}',['review']],
];
const dir=await fs.mkdtemp(path.join(os.tmpdir(),'cue-args-'));
try {
 const independentlyCheck=async(query,expected,out)=>{
  const bytes=Buffer.from(query), start=expected?Buffer.byteLength(query.slice(0,query.lastIndexOf(expected))):bytes.length;
  const end=start+Buffer.byteLength(expected);
  const original=path.join(dir,'input.txt'),delivered=path.join(dir,'args.txt');
  await fs.writeFile(original,bytes);await fs.writeFile(delivered,out);
  const r=spawnSync(python,['-S','-B',path.join(import.meta.dirname,'span_receipt.py'),original,delivered,'--source-sha256',sha(bytes),'--start',String(start),'--end',String(end)],{encoding:'utf8'});
  if(![0,1].includes(r.status))throw Error(r.stderr);
  const p=JSON.parse(r.stdout);
  if(p.accepted!==(expected===out))throw Error('receipt disagreement');
  return p.accepted;
 };
 const cases=[];
 for(const [name,query,expected,route] of checks){
   const a=actual(query,commands),b=candidate(query,commands);
   if(JSON.stringify(a.canonicalPath)!==JSON.stringify(route)||JSON.stringify(b.canonicalPath)!==JSON.stringify(route)||a.commandToExecute!==b.commandToExecute)throw Error('route changed');
   const baseline=await independentlyCheck(query,expected,a.args),fixed=await independentlyCheck(query,expected,b.args);
   if(!fixed)throw Error('candidate argument mismatch');
   cases.push({name,expected_bytes:Buffer.byteLength(expected),baseline_bytes:Buffer.byteLength(a.args),baseline_exact:baseline,candidate_exact:fixed});
 }
 console.log(JSON.stringify({source_pinned:true,shell_executed:false,model_called:false,cases},null,2));
}finally{await fs.rm(dir,{recursive:true,force:true});}
