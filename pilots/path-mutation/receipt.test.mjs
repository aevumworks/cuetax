import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {capture,review} from './receipt.mjs';
test('atomic replace of selected link loses approved identity even though entry has desired bytes',{skip:process.platform==='win32'},()=>{
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'path-receipt-'));
 try{
  fs.writeFileSync(path.join(root,'target'),'a',{mode:0o600});fs.symlinkSync('target',path.join(root,'link'));
  let before=capture(root,['target','link']);
  fs.writeFileSync(path.join(root,'target'),'b');
  let after=capture(root,['link','target']);const expected=Object.fromEntries(after.rows.map(r=>[r.path,r.sha256]));
  assert.equal(review(before,after,expected).matched,true);
  fs.writeFileSync(path.join(root,'new'),'b',{mode:0o600});fs.renameSync(path.join(root,'new'),path.join(root,'link'));
  let broken=review(before,capture(root,['target','link']),expected);
  assert.equal(broken.matched,false);assert.ok(broken.failures.some(f=>f.field==='kind'));assert.ok(broken.failures.some(f=>f.field==='aliases'));
  fs.chmodSync(path.join(root,'target'),0o644);assert.ok(review(before,capture(root,['link','target']),expected).failures.some(f=>f.field==='mode'));
 }finally{fs.rmSync(root,{recursive:true,force:true})}
});
test('hardlinks, explicit approved digests, and rejection of missing/escaping/malformed paths',{skip:process.platform==='win32'},()=>{
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'path-receipt-'));
 try{
  fs.writeFileSync(path.join(root,'a'),'a');fs.linkSync(path.join(root,'a'),path.join(root,'b'));
  const before=capture(root,['a','b']);assert.equal(review(before,before).matched,true);
  fs.writeFileSync(path.join(root,'c'),'a');fs.renameSync(path.join(root,'c'),path.join(root,'b'));
  assert.ok(review(before,capture(root,['a','b'])).failures.some(f=>f.field==='aliases'));
  fs.symlinkSync('/etc/passwd',path.join(root,'escape'));assert.throws(()=>capture(root,['escape']));
  fs.symlinkSync('missing',path.join(root,'dangling'));assert.throws(()=>capture(root,['dangling']));
  assert.throws(()=>capture(root,['../a']));assert.throws(()=>review(before,before,{missing:'0'.repeat(64)}));
  assert.throws(()=>review(before,{...before,rows:before.rows.slice(0,1)}));
 }finally{fs.rmSync(root,{recursive:true,force:true})}
});
