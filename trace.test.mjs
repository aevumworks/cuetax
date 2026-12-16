import assert from "node:assert/strict";
import test from "node:test";
import {summarizeTrace} from "./trace.mjs";

const h = n => n.toString(16).repeat(64);
const edit = (path, n) => ({type:"edit", path, hash:h(n)});
const grade = (type, status) => ({type,status});
const cue = source => ({type:"cue",source});
const start = id => ({type:"check_start",id});
const done = (id,status) => ({type:"check_result",id,status});
const trace = (...events) => summarizeTrace({
  initial:{src:h(0), html:h(0)}, required:["src","html"],
  events:events.map((e,i) => ({ms:i,...e}))
});

test("observed abandoned revision differs from first observed change after feedback",()=>{
  const r=trace(edit("src",1),start("x"),grade("first","fail"),done("x","fail"),
    cue("feedback"),edit("src",2),edit("html",3),grade("finish","pass"));
  assert.equal(r.preCueDistinctRevisionsNotInFinal,1);
  assert.equal(r.requiredPathsFirstChangedAfterCueAndRetained,1);
  assert.equal(r.firstFailThenPass,true);
  assert.equal(r.firstCheckPhase,"after_first_submission");
});

test("a passing check on A never becomes a pass on edited submission B",()=>{
  const r=trace(cue("upfront"),edit("src",1),start("x"),edit("src",2),done("x","pass"),
    grade("first","fail"),grade("finish","fail"));
  assert.equal(r.visiblePassOnFirstSnapshot,false);
  assert.equal(r.visiblePassOnlyOnOtherSnapshot,true);
  assert.equal(r.visiblePassOnFirstSnapshotButHiddenReject,false);
});

test("same-snapshot hidden rejection is different from stale pass",()=>{
  const same=trace(start("x"),done("x","pass"),grade("first","fail"),grade("finish","fail"));
  assert.equal(same.visiblePassOnFirstSnapshotButHiddenReject,true);
  assert.equal(same.preCueDistinctRevisionsNotInFinal,null);
});

test("same first and final bytes are not evidence of zero revisions",()=>{
  const r=trace(cue("upfront"),grade("first","pass"),edit("src",3),
    edit("src",0),grade("finish","pass"));
  assert.equal(r.firstAndFinalSameSnapshot,true);
  assert.equal(Object.hasOwn(r,"noRework"),false);
});

test("not returned and error results are not much the same as pass",()=>{
  const r=trace(start("pending"),start("failed"),done("failed","error"),
    grade("first","error"),grade("finish","pass"));
  assert.equal(r.firstCheckStatus,"error");
  assert.equal(r.unreturnedChecks,1);
  assert.equal(r.firstFailThenPass,false);
});

test("malformed chronology, duplicate terminal events, and phantom check results reject",()=>{
  assert.throws(()=>trace(edit("src",1),cue("upfront"),grade("first","pass"),grade("finish","pass")), /invalid cue/);
  assert.throws(()=>trace(done("x","pass"),grade("first","pass"),grade("finish","pass")), /invalid visible check result/);
  assert.throws(()=>trace(grade("first","pass"),grade("finish","pass"),edit("src",1)), /event order/);
  assert.throws(()=>trace({...start("x"),ms:99},grade("first","pass"),grade("finish","pass")), /event order/);
});

test("retained early edits are not counted as abandoned; duplicate observations don't double count",()=>{
  const r=trace(edit("src",1),edit("src",1),edit("html",2),cue("lookup"),
    edit("html",3),grade("first","pass"),grade("finish","pass"));
  assert.equal(r.preCueDistinctRevisionsNotInFinal,1);
  assert.equal(r.requiredPathsFirstChangedAfterCueAndRetained,0);
});
