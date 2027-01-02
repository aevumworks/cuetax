import test from "node:test";
import assert from "node:assert/strict";
import {review} from "./matcher_repeat_receipt.mjs";
const a=[{id:"one",matches:true},{id:"two",matches:false}];
test("repeated outcomes agree",()=>assert.equal(review(a,[a[0],a[1],a[0]]).matches,true));
test("same case differs",()=>{let r=review(a,[a[0],a[1],{id:"one",matches:false}]);assert.deepEqual(r.inconsistent_ids,["one"]);assert.deepEqual(r.mismatch_indices,[2]);});
test("missing and extra",()=>{let r=review(a,[a[0],{id:"else",matches:true}]);assert.deepEqual(r.missing_ids,["two"]);assert.deepEqual(r.unexpected_indices,[1]);});
test("invalid approved rosters",()=>assert.throws(()=>review([a[0],a[0]],[])));
