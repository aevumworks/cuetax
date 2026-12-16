import assert from 'node:assert/strict';
import {baseline,build,grade} from './bench.mjs';

// Own checked-in data only. No model, candidate code or source files are modified.
const files=baseline();
const app='web/app.js', html='docs/index.html';
const original='tr("Reset","重置")', change='tr("Reset fields","重置字段")';
assert.equal(files[app].split(original).length,2);
const sourceOnly={...files,[app]:files[app].replace(original,change)};
const first=grade('label',sourceOnly,files);
const rebuilt={...sourceOnly,[html]:build(sourceOnly)};
const second=grade('label',rebuilt,files);
assert.deepEqual(first.issues,[{code:'STALE_BUNDLE',path:html}]);
assert.equal(second.pass,true);
console.log(JSON.stringify({
  scope:'Pinned example; the real evaluator does not run candidate code.',
  steps:[{step:'edit the button label but forget to rebuild',...first},
         {step:'regenerate the shipped HTML',...second}]
},null,2));
