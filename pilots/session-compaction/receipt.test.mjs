import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {review} from './receipt.mjs';
const rows=fs.readFileSync(new URL('observed.jsonl',import.meta.url),'utf8').trim().split('\n').map(JSON.parse);
const policy=JSON.parse(fs.readFileSync(new URL('contract.json',import.meta.url),'utf8'));
test('independently fixed cadence and item cap distinguish storage and replay',()=>{
 assert.equal(rows.length,8);
 const verdicts=rows.map(r=>review(policy,r));
 assert.deepEqual(verdicts.map(r=>r.matched),[true,false,false,false,true,false,true,true]);
 assert.deepEqual(verdicts.map(r=>r.totalItems),[650,2650,2150,2650,650,2650,800,650]);
 assert.deepEqual(verdicts[1].missing,[20,30,40,50,60]);
 assert.deepEqual(verdicts[2].missing,[]);
 assert.ok(verdicts[2].overBudget.length>0);
 assert.equal(verdicts[2].lastVisibleUsers,60);
});
test('missing turn and invalid or duplicate compaction fail closed',()=>{
 const r=rows[0];assert.throws(()=>review(policy,{...r,compacted:[10,10]}));
 assert.throws(()=>review(policy,{...r,modelInput:r.modelInput.slice(1)}));
 assert.throws(()=>review(policy,{...r,visibleUsers:r.visibleUsers.map(()=>100)}));
 assert.throws(()=>review({...policy,everyTurns:0},r));
 const changed=structuredClone(r);changed.modelInput[15]=31;assert.deepEqual(review(policy,changed).overBudget,[16]);
});
