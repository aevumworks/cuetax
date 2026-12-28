import {createHash} from 'node:crypto';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {capture,retrieve} from './reference.mjs';
const source = await readFile(process.argv[2]);
const sha = createHash('sha256').update(source).digest('hex');
assert.equal(sha,'c65f862822101c44b99aa364b64c50b4793e581a626d582338ce1f20f9bc7f3b');
const text=source.toString('utf8');
const start=text.indexOf('export function sanitizeFilenamePart(');
assert.ok(start>0);
const root=await mkdtemp(path.join(tmpdir(),'cue-output-ref-'));
try {
  const modulePath=path.join(root,'helper.ts');
  await writeFile(modulePath,"import path from 'node:path';\nimport * as fsPromises from 'node:fs/promises';\n"+text.slice(start));
  const {saveTruncatedToolOutput:save}=await import(pathToFileURL(modulePath));
  async function trial(name, records) {
    const expected=[];
    for(const [session, occurrence, tool, call, actualSession, payload] of records){
      const {outputFile}=await save(payload,tool,call,root+'/'+name,actualSession);
      const identity=[session,occurrence,tool,call.toString()];
      const receipt=await capture(root,identity,Buffer.from(payload));
      expected.push({identity,outputFile,payload,receipt});
    }
    return {name,logical_references:expected.length,
      original_distinct_paths:new Set(expected.map(x=>x.outputFile)).size,
      original_correct:(await Promise.all(expected.map(async x=>(await readFile(x.outputFile,'utf8'))===x.payload))).filter(Boolean).length,
      pinned_correct:(await Promise.all(expected.map(async x=>(await retrieve(root,x.receipt,x.identity)).toString('utf8')===x.payload))).filter(Boolean).length};
  }
  const results=[
    await trial('shared-counter',[['A','1','grep',1,undefined,'Α'],['B','1','grep',1,undefined,'Β'],['A','2','grep',1,undefined,'Γ']]),
    await trial('scoped-resume',[['A','3','grep',1,'A','A'],['B','3','grep',1,'B','B'],['A','4','grep',1,'A','C']]),
    await trial('sanitized-name',[['A','5','grep','a/b','A','first'],['A','6','grep','a?b','A','second']]),
  ];
  assert.deepEqual(results.map(x=>[x.original_distinct_paths,x.original_correct,x.pinned_correct]),[[1,1,3],[2,2,3],[1,1,2]]);
  console.log(JSON.stringify({source_sha256:sha,results},null,2));
} finally { await rm(root,{recursive:true,force:true}); }
