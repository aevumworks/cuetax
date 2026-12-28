import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const LIMIT=4*1024*1024, sha=x=>createHash('sha256').update(x).digest('hex');
const hex=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x);
function name(s){
 if(typeof s!=='string'||!s||s.includes('\\')||s.includes(':')||s.includes('\0')||s.split('/').some(x=>!x||x==='.'||x==='..'))throw Error('invalid relative path');
 return s;
}
function boundedRead(p){const st=fs.statSync(p);if(!st.isFile()||st.size>LIMIT)throw Error('invalid file or byte budget');const b=fs.readFileSync(p);if(b.length>LIMIT)throw Error('byte budget');return b;}
export function capture(root,names){
 if(!Array.isArray(names)||names.length<1||names.length>128||new Set(names).size!==names.length)throw Error('invalid roster');
 root=fs.realpathSync(root);const rows=[],identities=[];
 for(const n of [...names].map(name).sort()){
  const p=path.join(root,...n.split('/')),l=fs.lstatSync(p);
  const resolved=fs.realpathSync(p),rel=path.relative(root,resolved);
  if(!rel||rel==='..'||rel.startsWith('..'+path.sep)||path.isAbsolute(rel))throw Error('resolved path outside root');
  const st=fs.statSync(p,{bigint:true});
  if(!st.isFile()||st.ino===0n)throw Error('not a supported regular file');
  const kind=l.isSymbolicLink()?'symlink':l.isFile()?'file':null;
  if(!kind)throw Error('unsupported entry');
  rows.push({path:n,kind,target:rel.split(path.sep).join('/'),link_sha256:kind==='symlink'?sha(fs.readlinkSync(p,{encoding:'buffer'})):null,mode:process.platform==='win32'?null:Number(st.mode&0o777n),sha256:sha(boundedRead(p))});
  identities.push(st.dev+':'+st.ino);
 }
 for(let i=0;i<rows.length;i++)rows[i].aliases=rows.filter((_,j)=>identities[j]===identities[i]).map(x=>x.path);
 return {schema:1,platform:process.platform,rows};
}
function valid(s){
 if(s?.schema!==1||typeof s.platform!=='string'||!Array.isArray(s.rows)||s.rows.length<1||s.rows.length>128)throw Error('invalid snapshot');
 const map=new Map();
 for(const r of s.rows){name(r.path);name(r.target);if(map.has(r.path)||!['file','symlink'].includes(r.kind)||!hex(r.sha256)||!(r.link_sha256===null&&r.kind==='file'||hex(r.link_sha256)&&r.kind==='symlink')||!(r.mode===null||Number.isInteger(r.mode)&&r.mode>=0&&r.mode<=511)||!Array.isArray(r.aliases))throw Error('invalid snapshot row');map.set(r.path,r);}
 for(const r of map.values()){
  if(!r.aliases.includes(r.path)||new Set(r.aliases).size!==r.aliases.length||r.aliases.some(a=>!map.has(a)||JSON.stringify(map.get(a).aliases)!==JSON.stringify(r.aliases)))throw Error('invalid alias group');
 }
 return map;
}
export function review(before,after,expected={}){
 const a=valid(before),b=valid(after);
 if(before.platform!==after.platform||a.size!==b.size||[...a.keys()].some(k=>!b.has(k))||!expected||typeof expected!=='object'||Array.isArray(expected)||Object.entries(expected).some(([k,v])=>!a.has(k)||!hex(v)))throw Error('incompatible snapshots or expected digest');
 const failures=[];
 for(const [key,old] of a){
  const now=b.get(key);
  for(const field of ['kind','target','link_sha256','mode','aliases'])if(JSON.stringify(old[field])!==JSON.stringify(now[field]))failures.push({path:key,field});
  if(now.sha256!==(Object.hasOwn(expected,key)?expected[key]:old.sha256))failures.push({path:key,field:'sha256'});
 }
 return {matched:failures.length===0,checked:a.size,failures};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try {
  const [cmd,...args]=process.argv.slice(2);let out;
  if(cmd==='capture'&&args.length>=2)out=capture(args[0],args.slice(1));
  else if(cmd==='review'&&args.length===3)out=review(...args.map(p=>JSON.parse(boundedRead(p).toString('utf8'))));
  else throw Error('usage: capture ROOT PATH... | review BEFORE AFTER EXPECTED');
  console.log(JSON.stringify(out,null,2));if(out.matched===false)process.exitCode=1;
 }catch{console.error('Invalid or unavailable input; no files modified.');process.exitCode=2;}
}
