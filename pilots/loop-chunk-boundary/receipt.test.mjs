import test from 'node:test';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';import {review} from './receipt.mjs';
const text='a🙂b',contract={text_sha256:createHash('sha256').update(text).digest('hex'),detected:false,final_in_code:false};
const rows=[{name:'one',chunks:[text],detected:false,final_in_code:false},{name:'split-surrogate',chunks:[text.slice(0,2),text.slice(2)],detected:false,final_in_code:false}];
test('hash complete text across Unicode splits and require invariant decision/state',()=>{
 assert.equal(review(contract,rows).matched,true);
 const changed=structuredClone(rows);changed[1].final_in_code=true;
 assert.ok(review(contract,changed).failures.some(f=>f.reason==='partition_dependent'));
 const lost=structuredClone(rows);lost[1].chunks=['a','b'];assert.ok(review(contract,lost).failures.some(f=>f.reason==='different_text'));
 const dup=structuredClone(rows);dup[1].chunks=[text];assert.ok(review(contract,dup).failures.some(f=>f.reason==='insufficient_distinct_partitions'));
 assert.throws(()=>review(contract,[rows[0],rows[0]]));
 assert.throws(()=>review(contract,[rows[0],{...rows[1],chunks:['']}]));
});
