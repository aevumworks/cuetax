import test from 'node:test';
import assert from 'node:assert/strict';
import {review} from './receipt.mjs';
const pin='0'.repeat(64),other='1'.repeat(64);
const c={schema:'cuetax.token-count-origin.v1',request_sha256:pin,limit:10,require_remote:true};
const o={request_sha256:pin,remote_calls:1,remote_request_sha256:pin,remote_result:{status:'returned',count:10},returned_count:10};
test('actual zero must have explicit remote count',()=>{
 assert.equal(review(c,{...o,remote_result:{status:'returned',count:0},returned_count:0}).matched,true);
 const missing={...o,remote_result:{status:'returned',count:null},returned_count:0};
 assert.equal(review({...c,require_remote:false},missing).matched,false);
});
test('same result, wrong input or remote projection',()=>{
 assert.deepEqual(review(c,{...o,request_sha256:other}).reasons,['request_mismatch']);
 assert.deepEqual(review(c,{...o,remote_request_sha256:other}).reasons,['remote_request_mismatch']);
 assert.equal(review(c,{...o,returned_count:9}).matched,false);
});
test('transport failure cannot be relabeled remote',()=>{
 const failed={...o,remote_result:{status:'error',count:null}};
 assert.equal(review(c,failed).matched,false);
 assert.equal(review({...c,require_remote:false},failed).matched,true);
});
test('no call, exact budget and unavailable count',()=>{
 const local={...o,remote_calls:0,remote_request_sha256:null,remote_result:{status:'not_called',count:null}};
 assert.equal(review(c,local).matched,false);
 assert.equal(review({...c,require_remote:false},local).matched,true);
 assert.equal(review(c,{...o,returned_count:11,remote_result:{status:'returned',count:11}}).matched,false);
 assert.equal(review({...c,require_remote:false},{...local,returned_count:null}).matched,false);
});
test('malformed evidence fails closed',()=>{
 for(const bad of [{...o,remote_calls:2},{...o,remote_request_sha256:null},{...o,returned_count:-1},{...o,remote_result:{status:'not_called',count:null}},{...o,remote_result:{status:'returned',count:1.5}},{...o,extra:true}])assert.throws(()=>review(c,bad));
});

import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
test('CLI exact contract, wrong pin, and rejected observation',()=>{
 const dir=mkdtempSync(join(tmpdir(),'cuetax-count-cli-'));
 try{
  const bytes=Buffer.from(JSON.stringify(c)), cp=join(dir,'approved.json'),op=join(dir,'observed.json');
  writeFileSync(cp,bytes);writeFileSync(op,JSON.stringify(o));
  const hash=createHash('sha256').update(bytes).digest('hex');
  const run=h=>spawnSync(process.execPath,[join(import.meta.dirname,'receipt.mjs'),cp,op,h],{encoding:'utf8'});
  assert.equal(run(hash).status,0);
  assert.equal(run(other).status,2);
  writeFileSync(op,JSON.stringify({...o,remote_request_sha256:other}));
  assert.equal(run(hash).status,1);
  writeFileSync(op,'{');assert.equal(run(hash).status,2);
 }finally{rmSync(dir,{recursive:true,force:true});}
});
