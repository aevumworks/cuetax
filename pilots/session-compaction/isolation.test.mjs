import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import {assertNoAncestorModules} from './isolation.mjs';
test('fixture accepts own dependency directory but refuses ancestor fallback',()=>{
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'compaction-isolation-'));
 try {
  const fixture=path.join(root,'fixture');fs.mkdirSync(fixture);fs.mkdirSync(path.join(fixture,'node_modules'));
  assert.doesNotThrow(()=>assertNoAncestorModules(fixture));
  fs.mkdirSync(path.join(root,'node_modules'));
  assert.throws(()=>assertNoAncestorModules(fixture),/Ancestor node_modules/);
 }finally{fs.rmSync(root,{recursive:true,force:true})}
});
