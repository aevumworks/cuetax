/** Read an approved query roster and observed local type display rows. */
import {createHash} from "node:crypto";
import {openSync,readSync,closeSync,fstatSync} from "node:fs";
import {review} from "./receipt.mjs";
const MAX=4*1024*1024;
function bounded(file){
  const fd=openSync(file,"r");
  try{
    const stat=fstatSync(fd);
    if(!stat.isFile()||stat.size>MAX)throw Error("file size");
    const b=Buffer.alloc(stat.size), n=readSync(fd,b,0,b.length,0);
    if(n!==stat.size)throw Error("incomplete read");
    return b;
  }finally{closeSync(fd);}
}
try{
  const [a,b,pin]=process.argv.slice(2);
  if(process.argv.length!==5||!/^[a-f0-9]{64}$/.test(pin))throw Error("usage: review.mjs approved.json observation.json APPROVED_SHA256");
  const plan=bounded(a);
  if(createHash("sha256").update(plan).digest("hex")!==pin)throw Error("approval pin mismatch");
  const result=review(JSON.parse(plan),JSON.parse(bounded(b)));
  console.log(JSON.stringify(result));process.exitCode=result.matched?0:1;
}catch(err){console.log(JSON.stringify({status:"unavailable",reason:String(err.message)}));process.exitCode=2;}
