// Exact source, fake countTokens transport: no provider, account or API.
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {review} from './receipt.mjs';
const digest=x=>createHash('sha256').update(x).digest('hex');
const src=await fs.readFile(process.argv[2]);
const sourceHash=digest(src);
if(sourceHash!=='f7e1ebfd8dcb651622bf4280bf83adb0d73a94a3de21e486a4a5a51c5dfee95a')throw Error('source pin');
const dir=await fs.mkdtemp(path.join(os.tmpdir(),'cuetax-count-origin-'));
try{
 await fs.writeFile(path.join(dir,'tokenCalculation.ts'),src);
 await fs.writeFile(path.join(dir,'debugLogger.js'),'export const debugLogger={debug(){}};\n');
 const {calculateRequestTokenCount}=await import(pathToFileURL(path.join(dir,'tokenCalculation.ts')));
 const image={inlineData:{mimeType:'image/png',data:'fixture'}};
 const pdf={fileData:{mimeType:'application/pdf',fileUri:'fixture'}};
 const nested={functionResponse:{name:'tool',response:'ok',parts:[image]}};
 const cases=[];
 for(const [name,request,behavior,remoteRequired] of [
 ['plain_text','abcd','number',false],
 ['plain_remote_required','abcd','number',true],
 ['top_image',[image],'number',true],
 ['top_pdf',[pdf],'number',true],
 ['nested_image',[nested],'number',true],
 ['mixed_top_and_nested',[image,nested],'number',true],
 ['image_transport_error',[image],'error',true],
 ['local_allowed_after_error',[image],'error',false],
 ['image_missing_total',[image],'missing',true],
 ['image_missing_total_local_allowed',[image],'missing',false],
 ['image_zero_total',[image],'zero',true],
 ['image_count_over_limit',[image],'large',true],
 ]){
  const requestHash=digest(JSON.stringify({model:'fixture-model',contents:[{role:'user',parts:typeof request==='string'?[{text:request}]:request}]}));
  let calls=0, remoteRequestHash=null, remoteResult={status:'not_called',count:null};
  const transport={countTokens:async payload=>{
   calls++;remoteRequestHash=digest(JSON.stringify(payload));
   if(payload.model!=='fixture-model'||!Array.isArray(payload.contents[0].parts))throw Error('unexpected request');
   if(behavior==='error'){remoteResult={status:'error',count:null};throw Error('fictional transport failure');}
   const count=behavior==='missing'?null:behavior==='zero'?0:behavior==='large'?10001:789;
   remoteResult={status:'returned',count};return count===null?{}:{totalTokens:count};
  }};
  const returned=await calculateRequestTokenCount(request,transport,'fixture-model');
  const contract={schema:'cuetax.token-count-origin.v1',request_sha256:requestHash,limit:10000,require_remote:remoteRequired};
  const observation={request_sha256:requestHash,remote_calls:calls,remote_request_sha256:remoteRequestHash,remote_result:remoteResult,returned_count:returned};
  const result=review(contract,observation);
  cases.push({name,remote_calls:calls,returned_count:returned,...result});
 }
 console.log(JSON.stringify({source_sha256:sourceHash,model_called:false,cases},null,2));
}finally{await fs.rm(dir,{recursive:true,force:true});}
