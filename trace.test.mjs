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

test("late failure from different checkpoint looks identical without designated provenance",()=>{
  const oldCheck = [edit("src",1), {type:"checkpoint",id:"candidate-x"}, start("x"), edit("src",2)];
  const wrongCheck = [edit("src",1), {type:"checkpoint",id:"candidate-x"}, edit("src",2), start("x")];
  const tail = [grade("first","fail"), done("x","fail"), {type:"cue",source:"feedback",resultId:"x"},
    edit("html",3), grade("finish","pass")];
  assert.deepEqual(trace(...oldCheck,...tail),trace(...wrongCheck,...tail));
  const evaluate = prefix => summarizeTrace({
    initial:{src:h(0), html:h(0)},required:["src","html"],
    intervention:{checkpoint:"candidate-x",checkId:"x",deliveryPhase:"after_first_submission"},
    events:[...prefix,...tail].map((e,ms)=>({ms,...e}))
  }).intervention;
  assert.deepEqual(evaluate(oldCheck), {
    checkpointSeen:true,checkStarted:true,checkedDesignatedSnapshot:true,designatedStatus:"fail",
    deliveryPhase:"after_first_submission",feedbackLinked:true,deviations:[]
  });
  const wrong = evaluate(wrongCheck);
  assert.equal(wrong.checkedDesignatedSnapshot,false);
  assert.equal(wrong.designatedStatus,"fail");
  assert.deepEqual(wrong.deviations,["DESIGNATED_SNAPSHOT_MISMATCH"]);
});

test("unreturned designated check cannot be hidden by a different feedback cue",()=>{
  const events = [edit("src",1), {type:"checkpoint",id:"x0"}, start("x"), start("other"),
    done("other","fail"), {type:"cue",source:"feedback",resultId:"other"},
    grade("first","fail"), grade("finish","fail")];
  const out=summarizeTrace({
    initial:{src:h(0)}, required:["src"],
    intervention:{checkpoint:"x0",checkId:"x",deliveryPhase:"after_first_submission"},
    events:events.map((e,ms)=>({ms,...e}))
  });
  assert.equal(out.intervention.checkedDesignatedSnapshot,true);
  assert.equal(out.intervention.designatedStatus,null);
  assert.equal(out.intervention.feedbackLinked,false);
  assert.deepEqual(out.intervention.deviations,[
    "DESIGNATED_RESULT_NOT_RETURNED","FEEDBACK_NOT_LINKED_TO_DESIGNATED_RESULT"
  ]);
});

test("a same-snapshot result at the wrong phase remains a protocol deviation",()=>{
  const events=[{type:"checkpoint",id:"x0"},start("x"),done("x","fail"),grade("first","fail"),grade("finish","fail")];
  const out=summarizeTrace({
    initial:{src:h(0)}, required:["src"],
    intervention:{checkpoint:"x0",checkId:"x",deliveryPhase:"after_first_submission"},
    events:events.map((e,ms)=>({ms,...e}))
  });
  assert.deepEqual(out.intervention.deviations,["RESULT_DELIVERED_IN_WRONG_PHASE"]);
});

test("cache reuse, actual edits, no-op edits and reverts preserve exact checkpoint identity",()=>{
  const paths=["20","3","日本語","a b","é","e\u0301","😀"];
  const initial=Object.fromEntries(paths.map((p,i)=>[p,h(i)]));
  const required=[...paths];
  for(let bits=0;bits<256;bits++){
    const state={...initial}, events=[];
    const add=e=>events.push({ms:events.length,...e});
    const apply=(path,value)=>{
      state[path]=value;
      add({type:"edit",path,hash:value});
    };
    const same=(a,b)=>paths.every(p=>a[p]===b[p]);
    if(bits&1)apply(paths[0],h(15));
    add({type:"checkpoint",id:"x0"});
    const checkpoint={...state};
    if(bits&2)apply(paths[1],h(14));
    if(bits&4)apply(paths[1],state[paths[1]]); // no-op
    add(start("x"));
    const checked={...state};
    if(bits&8)apply(paths[2],h(13));
    if(bits&16)apply(paths[1],initial[paths[1]]);
    add(done("x","pass"));
    if(bits&32)apply(paths[0],initial[paths[0]]);
    add(grade("first","fail"));
    const submitted={...state};
    if(bits&64)apply(paths[2],initial[paths[2]]);
    if(bits&128)apply(paths[0],h(12));
    add(grade("finish","pass"));
    const r=summarizeTrace({initial,required,events,
      intervention:{checkpoint:"x0",checkId:"x",deliveryPhase:"before_first_submission"}});
    assert.equal(r.intervention.checkedDesignatedSnapshot,same(checkpoint,checked));
    assert.deepEqual(r.intervention.deviations,same(checkpoint,checked)?[]:["DESIGNATED_SNAPSHOT_MISMATCH"]);
    assert.equal(r.visiblePassOnFirstSnapshot,same(checked,submitted));
    assert.equal(r.visiblePassOnlyOnOtherSnapshot,!same(checked,submitted));
    assert.equal(r.visiblePassOnFirstSnapshotButHiddenReject,same(checked,submitted));
    assert.equal(r.firstAndFinalSameSnapshot,same(submitted,state));
  }
});

test("long repeated checks retain first phase and designated result independently",()=>{
  const initial={src:h(0)},events=[];
  const add=e=>events.push({ms:events.length,...e});
  add({type:"cue",source:"upfront"});
  for(let i=0;i<10000;i++){
    add(start("pre-"+i));add(done("pre-"+i,"pass"));
  }
  add(edit("src",1));add({type:"checkpoint",id:"designated"});
  add(start("selected"));add(grade("first","fail"));
  add(done("selected","pass"));
  for(let i=0;i<10000;i++){
    add(start("post-"+i));add(done("post-"+i,"pass"));
  }
  add(start("pending"));add(grade("finish","pass"));
  const r=summarizeTrace({initial,required:["src"],events,
    intervention:{checkpoint:"designated",checkId:"selected",deliveryPhase:"after_first_submission"}});
  assert.equal(r.checkResults,20001);
  assert.equal(r.unreturnedChecks,1);
  assert.equal(r.firstCheckStatus,"pass");assert.equal(r.firstCheckPhase,"before_first_submission");
  assert.equal(r.visiblePassOnFirstSnapshot,false);assert.equal(r.visiblePassOnlyOnOtherSnapshot,true);
  assert.equal(r.visiblePassOnFirstSnapshotButHiddenReject,false);
  assert.equal(r.intervention.checkedDesignatedSnapshot,true);
  assert.equal(r.intervention.designatedStatus,"pass");assert.deepEqual(r.intervention.deviations,[]);
});
