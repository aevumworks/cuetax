import test from 'node:test';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';import {estimate,review} from './receipt.mjs';
const pin=b=>createHash('sha256').update(b).digest('hex'),fr=(response,parts)=>({functionResponse:{name:'tool',response,...(parts?{parts}:{})}});
test('UTF-16 weighted policy only, floor once, attribution and exact pinned budget',()=>{
 const text='你'.repeat(100001),a=estimate([{text}]),b=estimate([{text:text.slice(0,50000)},{text:text.slice(50000)}]);
 assert.equal(a.estimated_tokens_floor,150001);assert.equal(b.estimated_tokens_floor,a.estimated_tokens_floor);
 const t=estimate([fr('你'.repeat(6000))]);assert.equal(t.estimated_tokens_floor,9001);assert.equal(t.text_quarter_tokens,0);assert.equal(t.tool_quarter_tokens,36004);
 assert.equal(estimate([fr({output:'你'.repeat(6000)})]).estimated_tokens_floor,9004);
 assert.equal(estimate([fr('🙂')]).estimated_tokens_floor,4);
 const raw=Buffer.from(JSON.stringify([fr('你'.repeat(6000))]));
 assert.equal(review(raw,pin(raw),9001).matched,true);assert.equal(review(raw,pin(raw),9000).matched,false);
 assert.throws(()=>review(raw,'0'.repeat(64),9001));assert.throws(()=>review(Buffer.from([0xff]),pin(Buffer.from([0xff])),9001));
});
test('unsupported media, unknown keys, and deeper nested modality refuse instead of estimating zero',()=>{
 for(const part of [{inlineData:{mimeType:'image/png'}},{text:'x',other:'y'},{functionResponse:{name:'tool',response:'x',id:'extra'}},{functionResponse:{name:'tool',parts:'bad'}},fr('',[fr('',[fr('',[fr('',[{text:'你'}])])])])])assert.throws(()=>estimate([part]));
 assert.equal(estimate([fr('',[{text:'你'.repeat(6000)}])]).estimated_tokens_floor,9001);
});
