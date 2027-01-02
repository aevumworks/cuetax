/** Recheck an exact public, synthetic project fixture without modifying it. */
import {readFileSync,writeFileSync,existsSync,mkdtempSync,rmSync,readdirSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,resolve} from "node:path";
import {tmpdir} from "node:os";
import {spawnSync} from "node:child_process";
import {createRequire} from "node:module";
import {audit,checkProject} from "./isolated_typecheck_receipt.mjs";
const require=createRequire(import.meta.url);
const root=resolve(process.argv[2]);
const compiler=join(root,"node_modules/typescript/lib/typescript.js"),ts=require(compiler);
const runner=join(root,"node_modules/vitest/vitest.mjs");
function invoke(id){
  const r=spawnSync(process.execPath,[runner,"run","--reporter=dot"],{cwd:join(root,id),encoding:"utf8",timeout:30000});
  if(r.error||r.signal||r.status===null)throw Error("test runner unavailable");
  return r.status===0;
}
function tracked(dir){
  const out=[];
  for(const e of readdirSync(dir,{withFileTypes:true})){
    if(["node_modules",".git"].includes(e.name))continue;
    let p=join(dir,e.name);
    if(e.isDirectory())out.push(...tracked(p));
    else if(e.isFile())out.push([p,createHash("sha256").update(readFileSync(p)).digest("hex")]);
  }
  return out.sort((a,b)=>a[0].localeCompare(b[0]));
}
// The disposable upstream fixture is a public, hash-pinned reproduction.
// A fresh isolated compiler is the acceptance control; no production repo.
const old=join(root,"node_modules/vitest/dist/tsconfig.tmp.tsbuildinfo");
if(existsSync(old))rmSync(old);
const initial=invoke("project-b"),a=invoke("project-a"),b=invoke("project-b");
const before=tracked(root);
const result=audit(ts,[{id:"project-a",config:"project-a/tsconfig.json",runner_passed:a},{id:"project-b",config:"project-b/tsconfig.json",runner_passed:b}],root);
if(JSON.stringify(before)!==JSON.stringify(tracked(root)))throw Error("source changed during compiler audit");
const d=mkdtempSync(join(tmpdir(),"typecheck-receipt-"));
try{
  const manifest=join(d,"manifest.json");
  writeFileSync(manifest,JSON.stringify([{id:"project-a",config:join(root,"project-a/tsconfig.json"),runner_passed:a},{id:"project-b",config:join(root,"project-b/tsconfig.json"),runner_passed:b}]));
  const cli=spawnSync(process.execPath,[resolve("isolated_typecheck_receipt.mjs"),compiler,manifest],{encoding:"utf8",timeout:30000});
  if(cli.status!==1||JSON.stringify(JSON.parse(cli.stdout))!==JSON.stringify(result))throw Error("CLI audit differs");
}finally{rmSync(d,{recursive:true,force:true});}
const controls=mkdtempSync(join(tmpdir(),"typecheck-controls-"));
let controlResults=[];
try{
  const config=join(controls,"tsconfig.json"),source=join(controls,"ordinary.ts");
  const saveConfig=options=>writeFileSync(config,JSON.stringify({compilerOptions:{strict:true,skipLibCheck:true,types:[],...options},files:["ordinary.ts"]}));
  writeFileSync(source,"const ordinary: number = 3;\n");saveConfig({incremental:true,tsBuildInfoFile:"cache.tsbuildinfo"});
  let r=checkProject(ts,config);if(r.status!=="pass"||existsSync(join(controls,"cache.tsbuildinfo")))throw Error("fresh compile emitted cache");
  controlResults.push({case:"ordinary",status:r.status,cache_absent:true});
  writeFileSync(source,"const ordinary: number = 'three';\n");
  r=checkProject(ts,config);if(r.status!=="type_errors"||!r.codes.includes(2322)||existsSync(join(controls,"cache.tsbuildinfo")))throw Error("expected independent diagnostic");
  controlResults.push({case:"type-mismatch",status:r.status,codes:r.codes,cache_absent:true});
  saveConfig({composite:true});r=checkProject(ts,config);if(r.status!=="unsupported_project")throw Error("composite was not rejected");
  controlResults.push({case:"composite",status:r.status});
  writeFileSync(config,"{");r=checkProject(ts,config);if(r.status!=="config_error")throw Error("malformed config was not rejected");
  controlResults.push({case:"incomplete-config",status:r.status});
}finally{rmSync(controls,{recursive:true,force:true});}
console.log(JSON.stringify({typescript:ts.version,vitest:require(join(root,"node_modules/vitest/package.json")).version,initial_b_pass:initial,result,source_unchanged:true,cli_exact:true,controls:controlResults},null,2));
