// A declared remote-count contract; never evaluates or sends the request.
import {createHash} from 'node:crypto';
import {readFileSync,statSync} from 'node:fs';
import {pathToFileURL} from 'node:url';

const digest=b=>createHash('sha256').update(b).digest('hex');
const exact=(o,keys)=>o!==null && typeof o==='object' && !Array.isArray(o) &&
 Object.keys(o).sort().join('|')===keys.slice().sort().join('|');
const uint=n=>Number.isSafeInteger(n)&&n>=0;
const hex=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);

// Local estimates remain useful, but cannot satisfy a remote-required contract.
// The caller must independently capture the actually observed call and return.
export function review(contract,observed){
 if(!exact(contract,['schema','request_sha256','limit','require_remote'])||
    contract.schema!=='cuetax.token-count-origin.v1'||!hex(contract.request_sha256)||
    !uint(contract.limit)||typeof contract.require_remote!=='boolean')throw Error('invalid contract');
 if(!exact(observed,['request_sha256','remote_calls','remote_request_sha256','remote_result','returned_count'])||
    !hex(observed.request_sha256)||![0,1].includes(observed.remote_calls)||
    !(observed.remote_request_sha256===null||hex(observed.remote_request_sha256))||
    !exact(observed.remote_result,['status','count'])||
    !['not_called','error','returned'].includes(observed.remote_result.status)||
    !(observed.returned_count===null||uint(observed.returned_count)))throw Error('invalid observation');
 const {status,count}=observed.remote_result;
 if((observed.remote_calls===0)!==(status==='not_called')||
    (observed.remote_calls===0)!==(observed.remote_request_sha256===null)||
    (status!=='returned'&&count!==null)||
    !(count===null||uint(count)))throw Error('inconsistent observation');
 const origin=status==='returned'&&count!==null&&count===observed.returned_count?'remote':
    status==='returned'?'unverified_remote_result':status==='error'?'local_after_error':'local';
 const reasons=[];
 if(observed.request_sha256!==contract.request_sha256)reasons.push('request_mismatch');
 if(observed.remote_calls===1&&observed.remote_request_sha256!==contract.request_sha256)reasons.push('remote_request_mismatch');
 if(origin==='unverified_remote_result')reasons.push('unverified_remote_result');
 if(contract.require_remote&&origin!=='remote')reasons.push('remote_required');
 if(observed.returned_count===null)reasons.push('count_unavailable');
 else if(observed.returned_count>contract.limit)reasons.push('over_limit');
 return {origin,matched:reasons.length===0,reasons};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 try{
  const [contractPath,observedPath,pin]=process.argv.slice(2);
  if(process.argv.length!==5||!hex(pin))throw Error('usage');
  const bounded=p=>{if(statSync(p).size>65536)throw Error('size');const b=readFileSync(p);if(b.length>65536)throw Error('size');return b;};
  const c=bounded(contractPath);if(digest(c)!==pin)throw Error('contract pin');
  const result=review(JSON.parse(c),JSON.parse(bounded(observedPath)));
  console.log(JSON.stringify(result));process.exitCode=result.matched?0:1;
 }catch{console.error('token-count evidence unavailable');process.exitCode=2;}
}
