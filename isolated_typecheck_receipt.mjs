/** Use a fresh in-memory TypeScript program for each named local project. */
import {readFileSync} from "node:fs";
import {resolve,dirname} from "node:path";
import {createRequire} from "node:module";
import {pathToFileURL} from "node:url";
const require=createRequire(import.meta.url);
function summarize(ts,diagnostics){
  const errors=diagnostics.filter(d=>d.category===ts.DiagnosticCategory.Error);
  return {error_count:errors.length,codes:[...new Set(errors.map(d=>d.code))].sort((a,b)=>a-b)};
}
export function checkProject(ts,config){
  const parsedFile=ts.readConfigFile(config,ts.sys.readFile);
  if(parsedFile.error)return {status:"config_error",...summarize(ts,[parsedFile.error])};
  const parsed=ts.parseJsonConfigFileContent(parsedFile.config,ts.sys,dirname(config),undefined,config);
  if(parsed.errors.length)return {status:"config_error",...summarize(ts,parsed.errors)};
  if(parsed.projectReferences?.length||parsed.options.composite)return {status:"unsupported_project",error_count:0,codes:[]};
  // No emit, incremental builder or reusable program is created.
  const program=ts.createProgram({rootNames:parsed.fileNames,options:{...parsed.options,noEmit:true}});
  const r=summarize(ts,ts.getPreEmitDiagnostics(program));
  return {status:r.error_count?"type_errors":"pass",...r};
}
export function audit(ts,projects,root){
  if(!Array.isArray(projects)||projects.length<1||projects.length>100)throw Error("bounded project roster required");
  const seen=new Set(),out=[];
  for(const p of projects){
    if(!p||typeof p.id!=="string"||!p.id||seen.has(p.id)||typeof p.config!=="string"||typeof p.runner_passed!=="boolean")throw Error("unique project IDs, explicit configs and runner truth required");
    seen.add(p.id);
    const r=checkProject(ts,resolve(root,p.config));
    const known=["pass","type_errors"].includes(r.status);
    out.push({id:p.id,runner_passed:p.runner_passed,...r,runner_agrees:known?(p.runner_passed===(r.status==="pass")):null});
  }
  return {all_pass:out.every(r=>r.status==="pass"),all_agree:out.every(r=>r.runner_agrees===true),projects:out};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 try{
   if(process.argv.length!==4)throw Error("usage: node isolated_typecheck_receipt.mjs typescript.js manifest.json");
   const compiler=require(resolve(process.argv[2])),manifest=resolve(process.argv[3]);
   const r=audit(compiler,JSON.parse(readFileSync(manifest,"utf8")),dirname(manifest));
   console.log(JSON.stringify(r,null,2));
   process.exitCode=r.projects.some(p=>p.runner_agrees===null)?2:r.all_pass&&r.all_agree?0:1;
 }catch(e){console.log(JSON.stringify({error:String(e.message)}));process.exitCode=2;}
}
