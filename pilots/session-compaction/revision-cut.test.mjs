import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {reviewRevisionCut} from './revision-cut-receipt.mjs';
const rows=JSON.parse(readFileSync(new URL('./revision-cut-observed.json',import.meta.url),'utf8'));
test('ten independently scoped native and storage-control traces',()=>{
  assert.equal(rows.length,10);
  for(const row of rows){
    assert.deepEqual(reviewRevisionCut(row),row.verdict);
    assert.equal(row.verdict.matched,row.path==='revision-cas'||row.mode==='unchanged');
  }
});
test('equal payload is not equal row generation',()=>{
  const row=rows.find(x=>x.mode==='equal-renewal'&&x.path==='native');
  assert.equal(row.before.contentSha256,row.atResponse.contentSha256);
  assert.notDeepEqual(row.before.ids,row.atResponse.ids);
  assert.equal(reviewRevisionCut(row).matched,false);
});
test('inconsistent, backward and malformed snapshot evidence refused',()=>{
  const row=rows[0];
  for(const change of [
    {candidateSha256:'xyz'},
    {atResponse:{...row.atResponse,revision:0}},
    {atResponse:{...row.atResponse,ids:[66]}},
    {after:{...row.after,revision:0}},
    {after:{...row.after,ids:[1,1]}},
  ])assert.throws(()=>reviewRevisionCut({...row,...change}));
});
test('candidate hash and revision must both match in stable control',()=>{
  const row=rows[0];
  assert.equal(reviewRevisionCut({...row,candidateSha256:'0'.repeat(64)}).matched,false);
  assert.equal(reviewRevisionCut({...row,after:row.before}).matched,false);
});
