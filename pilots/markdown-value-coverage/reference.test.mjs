import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {sameKeys,coverage} from './reference.mjs';

test('literal key sets, not delimiter-joined names',()=>{
  assert.equal(sameKeys([{'a,b':1},{a:2,b:3}]),false);
  assert.equal(sameKeys([{'a,b':1,c:2},{a:3,'b,c':4}]),false);
  assert.equal(sameKeys([{a:1,b:2},{b:3,a:4}]),true);
  assert.equal(sameKeys([{},{}]),true);
  assert.equal(sameKeys([{a:1},null]),false);
});
test('missing, duplicate and unplanned markers are distinct',()=>{
  assert.deepEqual(coverage(['MARK_0000','MARK_0001'],'MARK_0001 MARK_0000'),
    {matched:true,missing:[],duplicated:[],extra:[]});
  assert.deepEqual(coverage(['MARK_0000','MARK_0001'],'MARK_0000 MARK_0000 MARK_0099'),
    {matched:false,missing:['MARK_0001'],duplicated:['MARK_0000'],extra:['MARK_0099']});
  assert.throws(()=>coverage(['MARK_0000','MARK_0000'],'MARK_0000'),TypeError);
  assert.equal(coverage(['MARK_0000'],'MARK_00000').matched,false);
});
test('native recorded matrix keeps negative and positive controls',async()=>{
  const r=JSON.parse(await readFile(new URL('./observed.json',import.meta.url),'utf8'));
  assert.equal(r.cases,128);
  assert.deepEqual(r.summary,{native:{calls:128,missing:216,matched:16},explicit:{calls:128,missing:0,matched:128}});
  assert.equal(r.examples.length,4);
  for(const e of r.examples) {
    const expected=e.rows.flatMap(row=>Object.values(row));
    assert.deepEqual(coverage(expected,e.native).missing,e.missing);
  }
});
