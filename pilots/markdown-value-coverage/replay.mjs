import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {sameKeys,coverage} from './reference.mjs';

const SOURCE='a250815519e2a89054a6b45efa82eff1df0c6f591ad1f3f2f391014651eadad0';
const path=process.argv[2];
if(!path||createHash('sha256').update(await readFile(path)).digest('hex')!==SOURCE)
  throw new Error('pinned reviewed public renderer required');
const {jsonToMarkdown}=await import(pathToFileURL(resolve(path)).href);

function keys(mask,tokens) {
  const out=[];
  let item=tokens[0];
  for(let i=0;i<tokens.length-1;i++) {
    if(mask&(1<<i)) {out.push(item);item=tokens[i+1];}
    else item+=','+tokens[i+1];
  }
  out.push(item);return out;
}

const summary={native:{calls:0,missing:0,matched:0},explicit:{calls:0,missing:0,matched:0}};
const examples=[];
for(const tokens of [['a','b','c','d'],['one','two','three','four'].sort()]) {
  for(let a=0;a<8;a++) for(let b=0;b<8;b++) {
    let next=0;
    const expected=[];
    const rows=[a,b].map(mask=>Object.fromEntries(keys(mask,tokens).map(key=>{
      const token='MARK_'+String(next++).padStart(4,'0');
      expected.push(token);
      return [key,token];
    })));
    const native=jsonToMarkdown(rows);
    // Route differently shaped objects independently instead of merging columns.
    const control=sameKeys(rows)?jsonToMarkdown(rows):rows.map(row=>jsonToMarkdown(row,1)).join('\n');
    for(const [kind,text] of [['native',native],['explicit',control]]) {
      const receipt=coverage(expected,text);
      const bucket=summary[kind];
      bucket.calls++;bucket.matched+=Number(receipt.matched);bucket.missing+=receipt.missing.length;
      if(kind==='native'&&!receipt.matched&&examples.length<4) examples.push({rows,native,missing:receipt.missing});
      if(kind==='explicit'&&!receipt.matched)throw new Error('independent marker coverage failed');
    }
  }
}
console.log(JSON.stringify({source_sha256:SOURCE,cases:128,summary,examples},null,2));
