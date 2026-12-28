import fs from 'node:fs/promises';import {createHash} from 'node:crypto';import {stripTypeScriptTypes} from 'node:module';import assert from 'node:assert/strict';import {review} from './receipt.mjs';
const source=await fs.readFile(process.argv[2],'utf8');const sha=createHash('sha256').update(source).digest('hex');assert.equal(sha,'f45c4eb345d2bba3b0920eb0858316e563cc1f2274f2883e5bea85efa7ce361a');
const start=source.indexOf('  private checkContentLoop('),end=source.indexOf('  private trimRecentHistory(');
const rs=source.indexOf('  private resetContentTracking('),re=source.indexOf('  private resetLlmCheckTracking(');
assert.ok(start>0&&end>start&&rs>end&&re>rs);
const constants=['CONTENT_LOOP_THRESHOLD','CONTENT_CHUNK_SIZE','MAX_HISTORY_LENGTH'].map(name=>{const m=source.match(new RegExp(`const ${name} = [0-9]+;`));assert.ok(m);return m[0]}).join('\n');
const fragment=source.slice(start,end)+source.slice(rs,re);
function make(s){return new Function('createHash',stripTypeScriptTypes(constants+'\nclass Fixture {streamContentHistory=""; contentStats=new Map();lastContentIndex=0;inCodeBlock=false;\n'+s+'\n}\n')+'\nreturn new Fixture();')(createHash);}
const divider='[+-_=*\\u2500-\\u257F]',bullet='[*-+]';
assert.equal(fragment.split(divider).length,2);assert.equal(fragment.split(bullet).length,2);
const regexOnly=fragment.replace(divider,'[+\\-_=*\\u2500-\\u257F]').replace(bullet,'[*+-]');
const code='ab'.repeat(150),suffix='cd'.repeat(150),startFence='```js\n',endFence='\n```';
const fixtures=[
 ['code_only_whole',[startFence+code+endFence]],
 ['code_only_aligned',[startFence,code,endFence]],
 ['code_only_split_open',['`','``js\n',code,endFence]],
 ['code_only_split_close',[startFence,code,'\n`','``']],
 ['code_then_text_aligned',[startFence,code,endFence,suffix]],
 ['code_then_text_split_close',[startFence,code,'\n`','``',suffix]],
 ['plain_whole',[suffix]],['plain_split',suffix.match(/.{1,7}/g)]
];
function run(fragment,chunks){
 const f=make(fragment);let detected=false,first=null;
 for(let i=0;i<chunks.length;i++){if(f.checkContentLoop(chunks[i])&&!detected){detected=true;first=i+1;}}
 return {detected,first_chunk:first,final_in_code:f.inCodeBlock};
}
const rows=fixtures.map(([name,chunks])=>({name,chunk_count:chunks.length,text_sha256:createHash('sha256').update(chunks.join('')).digest('hex'),actual:run(fragment,chunks),regex_only_candidate:run(regexOnly,chunks)}));
assert.ok(rows.every(r=>JSON.stringify(r.actual)===JSON.stringify(r.regex_only_candidate)));
assert.equal(rows[0].text_sha256,rows[1].text_sha256);assert.equal(rows[1].text_sha256,rows[2].text_sha256);assert.equal(rows[2].text_sha256,rows[3].text_sha256);assert.equal(rows[4].text_sha256,rows[5].text_sha256);
assert.deepEqual(rows.map(r=>r.actual.detected),[true,false,true,false,true,false,true,true]);
const groups=[];
for(const [name,indexes,expectedDetected,text] of [['fenced_only',[0,1,2,3],false,startFence+code+endFence],['fenced_then_plain',[4,5],true,startFence+code+endFence+suffix],['plain_only',[6,7],true,suffix]]){
 const observations=indexes.map(i=>({name:rows[i].name,chunks:fixtures[i][1],detected:rows[i].actual.detected,final_in_code:rows[i].actual.final_in_code}));
 const contract={text_sha256:createHash('sha256').update(text).digest('hex'),detected:expectedDetected,final_in_code:false};
 groups.push({name,receipt:review(contract,observations)});
}
assert.deepEqual(groups.map(g=>g.receipt.matched),[false,false,true]);
console.log(JSON.stringify({source_sha256:sha,isolated_content_methods:true,model_called:false,rows,groups},null,2));
