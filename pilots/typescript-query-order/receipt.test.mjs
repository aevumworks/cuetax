import test from "node:test";
import assert from "node:assert/strict";
import {review} from "./receipt.mjs";
const hash="a".repeat(64), plan={version:"7",cases:[{id:"a",source_sha256:hash}],schedules:["cold","warm"]};
const row=(schedule,display)=>({version:"7",id:"a",source_sha256:hash,schedule,display});
test("complete invariance and missing schedule",()=>{
  assert.equal(review(plan,[row("warm","number"),row("cold","number")]).matched,true);
  assert.deepEqual(review(plan,[row("cold","number")]).differences,[{id:"a",missing:["warm"],displays:null}]);
});
test("different displayed type",()=>{
  assert.equal(review(plan,[row("cold","1 | undefined"),row("warm","number")]).matched,false);
});
test("refuse duplicates and changed sources",()=>{
  assert.throws(()=>review(plan,[row("cold","number"),row("cold","number")]));
  assert.throws(()=>review(plan,[{...row("cold","number"),source_sha256:"b".repeat(64)}]));
  assert.throws(()=>review(plan,[{...row("cold","number"),version:"8"}]));
});
