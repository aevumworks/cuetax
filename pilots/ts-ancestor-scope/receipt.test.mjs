import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import path from 'node:path';import os from 'node:os';import {capture,review} from './receipt.mjs';
test('outside roster rejected without reading it, inside hash changes and missing roster found',()=>{
 const base=fs.mkdtempSync(path.join(os.tmpdir(),'typescript-roster-'));try{
  const root=path.join(base,'root');fs.mkdirSync(root);let f=path.join(root,'main.ts');fs.writeFileSync(f,'const x=1;');
  const approved=capture(root,f+'\n');assert.equal(review(approved,approved).matched,true);
  const outside=path.join(base,'does-not-exist.d.ts');
  const bad=capture(root,f+'\n'+outside+'\n');assert.equal(bad.outside_count,1);assert.equal(review(approved,bad).matched,false);assert.throws(()=>review(bad,bad));
  fs.writeFileSync(f,'const x=2;');assert.deepEqual(review(approved,capture(root,f+'\n')).changed,['main.ts']);
  const extra=path.join(root,'extra.ts');fs.writeFileSync(extra,'');assert.deepEqual(review(approved,capture(root,extra+'\n')).missing,['main.ts']);
  assert.throws(()=>capture(root,f+'\n'+f+'\n'));assert.throws(()=>capture(root,'error TS1234\n'));
 }finally{fs.rmSync(base,{recursive:true,force:true})}
});
test('linked source pointing outside approved root is not admitted',{skip:process.platform==='win32'},()=>{
 const base=fs.mkdtempSync(path.join(os.tmpdir(),'typescript-source-link-'));try{
  const root=path.join(base,'root');fs.mkdirSync(root);const outside=path.join(base,'outside.ts');fs.writeFileSync(outside,'private fixture');const link=path.join(root,'link.ts');fs.symlinkSync(outside,link);
  const result=capture(root,link+'\n');assert.equal(result.outside_count,1);assert.deepEqual(result.files,[]);
 }finally{fs.rmSync(base,{recursive:true,force:true})}
});
