import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const sha=b=>createHash('sha256').update(b).digest('hex');
const HEX=/^[0-9a-f]{64}$/;
const MAX_TOTAL=128*1024*1024,MAX_FILE=8*1024*1024,MAX_FILES=20000;
function bytes(p,max){const s=fs.statSync(p);if(!s.isFile()||s.size>max)throw Error('file budget');const b=fs.readFileSync(p);if(b.length>max)throw Error('file budget');return b;}
function within(root,p){const r=path.relative(root,p);return r!==''&&r!=='..'&&!r.startsWith('..'+path.sep)&&!path.isAbsolute(r);}
export function capture(root,list){
 root=fs.realpathSync(root);
 if(!fs.statSync(root).isDirectory()||typeof list!=='string'||Buffer.byteLength(list)>8*1024*1024)throw Error('invalid root/list');
 const lines=list.split(/\r?\n/);if(lines.at(-1)==='')lines.pop();
 if(!lines.length||lines.length>MAX_FILES)throw Error('source file roster budget');
 let outside=0,total=0;const rows=[],seen=new Set();
 for(const entry of lines){
  if(!path.isAbsolute(entry)||entry.includes('\0'))throw Error('expected absolute path per line, no diagnostics');
  const p=path.normalize(entry);if(seen.has(p))throw Error('duplicate path');seen.add(p);
  if(!within(root,p)){outside++;continue;} // no external file read
  const real=fs.realpathSync(p);
  if(!within(root,real)){outside++;continue;} // no external file read
  const b=bytes(real,MAX_FILE);total+=b.length;
  if(total>MAX_TOTAL)throw Error('total file budget');
  rows.push({path:path.relative(root,p).split(path.sep).join('/'),real:path.relative(root,real).split(path.sep).join('/'),size:b.length,sha256:sha(b)});
 }
 rows.sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
 return {schema:1,listed:lines.length,outside_count:outside,files:rows};
}
function valid(m){
 if(m?.schema!==1||!Number.isInteger(m.listed)||m.listed<1||m.listed>MAX_FILES||!Number.isInteger(m.outside_count)||m.outside_count<0||!Array.isArray(m.files)||m.files.length+m.outside_count!==m.listed)throw Error('invalid manifest');
 let map=new Map(),total=0;
 function rel(p){return typeof p==='string'&&p&&!p.includes('\\')&&!p.includes(':')&&!p.includes('\0')&&p.split('/').every(x=>x&&x!=='.'&&x!=='..');}
 for(const f of m.files){if(!rel(f.path)||!rel(f.real)||map.has(f.path)||typeof f.sha256!=="string"||!HEX.test(f.sha256)||!Number.isInteger(f.size)||f.size<0||f.size>MAX_FILE)throw Error('invalid file row');map.set(f.path,f);total+=f.size;}
 if(total>MAX_TOTAL)throw Error('total budget');return map;
}
export function review(approved,received){
 const a=valid(approved),b=valid(received);
 if(approved.outside_count!==0)throw Error('approved source list has external files');
 const missing=[],added=[],changed=[];
 for(const [p,f] of a){const r=b.get(p);if(!r)missing.push(p);else if(f.sha256!==r.sha256||f.size!==r.size||f.real!==r.real)changed.push(p);}
 for(const p of b.keys())if(!a.has(p))added.push(p);
 return {matched:received.outside_count===0&&!missing.length&&!added.length&&!changed.length,outside_count:received.outside_count,missing,added,changed};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{const [cmd,...args]=process.argv.slice(2);let result;
  if(cmd==='capture'&&args.length===2)result=capture(args[0],bytes(args[1],8*1024*1024).toString('utf8'));
  else if(cmd==='review'&&args.length===3){
   const expected=bytes(args[0],8*1024*1024);if(!HEX.test(args[2])||sha(expected)!==args[2])throw Error('approved pin');
   result=review(JSON.parse(expected),JSON.parse(bytes(args[1],8*1024*1024)));
  }else throw Error('usage');
  console.log(JSON.stringify(result,null,2));if(result.outside_count||result.matched===false)process.exitCode=1;
 }catch{console.error('Unavailable or malformed source-list evidence.');process.exitCode=2;}
}
