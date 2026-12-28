import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,rm,writeFile,unlink,readdir} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {capture,retrieve} from './reference.mjs';
test('immutable occurrence, exact bytes, wrong identity, tampered bytes',async()=>{
  const root=await mkdtemp(path.join(tmpdir(),'cue-ref-test-'));
  try{
    const id=['session','occurrence','grep','call'];
    const data=Buffer.from([0,255,10,22]);
    const receipt=await capture(root,id,data);
    assert.deepEqual(await retrieve(root,receipt,id),data);
    await assert.rejects(capture(root,id,Buffer.from('new!')), {code:'EEXIST'});
    assert.deepEqual(await retrieve(root,receipt,id),data);
    await assert.rejects(retrieve(root,receipt,['session','other','grep','call']));
    await assert.rejects(retrieve(root,{...receipt,leaf:'../secret'},id));
    await writeFile(path.join(root,receipt.leaf),Buffer.from([0,255,10,23]));
    await assert.rejects(retrieve(root,receipt,id),/changed/);
    await unlink(path.join(root,receipt.leaf));
    await assert.rejects(retrieve(root,receipt,id),{code:'ENOENT'});
  }finally{await rm(root,{recursive:true,force:true})}
});
test('same occurrence concurrent creation does not replace winner',async()=>{
  const root=await mkdtemp(path.join(tmpdir(),'cue-ref-race-'));
  try{
    const id=['s','o','t','c'];
    const data=[Buffer.from('one'),Buffer.from('two')];
    const result=await Promise.allSettled(data.map(bytes=>capture(root,id,bytes)));
    assert.equal(result.filter(x=>x.status==='fulfilled').length,1);
    assert.equal((await readdir(root)).length,1);
    const winner=result.findIndex(x=>x.status==='fulfilled');
    assert.deepEqual(await retrieve(root,result[winner].value,id),data[winner]);
  }finally{await rm(root,{recursive:true,force:true})}
});
