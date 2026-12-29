/** Compare admitted session snapshots against an approved candidate hash.
 * No history is changed. This cannot attest snapshot provenance or coverage. */
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const digest = x => typeof x==='string'&&/^[0-9a-f]{64}$/.test(x);
function snapshot(value) {
  if(!value||!Number.isSafeInteger(value.revision)||value.revision<0||
    !Array.isArray(value.ids)||value.ids.length>100000||
    value.ids.some(x=>!Number.isSafeInteger(x)||x<1)||new Set(value.ids).size!==value.ids.length||
    !digest(value.contentSha256))throw new Error('invalid admitted snapshot');
  return value;
}
function same(a,b) {
  return a.revision===b.revision&&a.contentSha256===b.contentSha256&&
    a.ids.length===b.ids.length&&a.ids.every((x,i)=>x===b.ids[i]);
}
export function reviewRevisionCut(evidence) {
  if(!evidence||!digest(evidence.candidateSha256))throw new Error('approved candidate hash required');
  const before=snapshot(evidence.before), current=snapshot(evidence.atResponse), after=snapshot(evidence.after);
  if(current.revision<before.revision||after.revision<current.revision)throw new Error('revision moved backward');
  if(before.revision===current.revision&&!same(before,current))throw new Error('same revision contradicts history identity');
  if(current.revision!==before.revision) {
    const matched=same(current,after);
    return {policy:'preserve_current_generation',matched,reason:matched?'stale_candidate_not_applied':'current_generation_changed'};
  }
  const matched=after.revision>current.revision&&after.contentSha256===evidence.candidateSha256;
  return {policy:'accept_exact_candidate',matched,reason:matched?'candidate_committed':'candidate_not_verified'};
}
function main() {
  try {
    if(process.argv.length!==3)throw new Error('usage: node revision-cut-receipt.mjs observations.json');
    const raw=readFileSync(process.argv[2]);
    if(raw.length>2*1024*1024)throw new Error('observation input too large');
    const rows=JSON.parse(raw);
    if(!Array.isArray(rows)||!rows.length||rows.length>1000)throw new Error('invalid observation roster');
    const results=rows.map(reviewRevisionCut);
    console.log(JSON.stringify({matched:results.filter(x=>x.matched).length,total:results.length,results},null,2));
    process.exitCode=results.every(x=>x.matched)?0:1;
  } catch(error){console.error(String(error.message));process.exitCode=2;}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)main();
