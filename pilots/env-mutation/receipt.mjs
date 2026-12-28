// Read-only comparison of explicitly selected, non-secret configuration fixtures.
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import fs from 'node:fs/promises';
import path from 'node:path';
const LIMIT=4*1024*1024;
const SHA=b=>createHash('sha256').update(b).digest('hex');
const decode=b=>new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(b);
const own=(o,k)=>Object.hasOwn(o,k);

export function loadDotenv(folder) {
 const require=createRequire(import.meta.url);
 const info=require(path.resolve(folder,'package.json'));
 if(info.name!=='dotenv'||info.version!=='17.1.0')throw Error('wrong parser version');
 return require(path.resolve(folder,'lib/main.js'));
}

export function receipt(dotenv,before,after,contract) {
 const {source_sha256:pin,start,end,target,value}=contract;
 if(!Buffer.isBuffer(before)||!Buffer.isBuffer(after)||before.length>LIMIT||after.length>LIMIT||
    SHA(before)!==pin||!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0||
    start>end||end>before.length||typeof target!=='string'||!/^[A-Za-z_][A-Za-z0-9_]*$/.test(target)||
    !(value===null||typeof value==='string'))throw Error('invalid contract');
 for(const b of [before,after,before.subarray(0,start),before.subarray(0,end)])decode(b);
 const old=dotenv.parse(before),now=dotenv.parse(after);
 let missing=0,changed=0,unexpected=0;
 for(const key of Object.keys(old)){
  if(key===target)continue;
  if(!own(now,key))missing++;
  else if(old[key]!==now[key])changed++;
 }
 for(const key of Object.keys(now))if(key!==target&&!own(old,key))unexpected++;
 const targetExact=value===null?!own(now,target):own(now,target)&&now[target]===value;
 const prefix=before.subarray(0,start),suffix=before.subarray(end);
 const lengthOK=after.length>=prefix.length+suffix.length;
 const untouched=lengthOK&&after.subarray(0,prefix.length).equals(prefix)&&
     after.subarray(after.length-suffix.length).equals(suffix);
 return {missing,changed,unexpected,target_exact:targetExact,unapproved_bytes_exact:untouched,
         accepted:missing===0&&changed===0&&unexpected===0&&targetExact&&untouched};
}
async function read(file) {
 const f=await fs.open(file,'r');
 try {
  const buf=Buffer.alloc(LIMIT+1);
  let offset=0;
  while(offset<buf.length){
   const r=await f.read(buf,offset,buf.length-offset,offset);
   if(!r.bytesRead)break;
   offset+=r.bytesRead;
  }
  if(offset>LIMIT)throw Error('input budget');
  return buf.subarray(0,offset);
 }finally{await f.close();}
}

if(process.argv[1]&&path.resolve(process.argv[1])===path.resolve(import.meta.filename)){
 try{
  const [pkg,before,after,contract]=process.argv.slice(2);
  const meta=JSON.parse(decode(await read(contract)));
  const r=receipt(loadDotenv(pkg),await read(before),await read(after),meta);
  console.log(JSON.stringify(r));
  process.exitCode=r.accepted?0:1;
 }catch{console.error('Invalid input or contract; no acceptance finding.');process.exitCode=2;}
}
