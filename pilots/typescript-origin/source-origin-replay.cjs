/* Real compiler input checks; all project data fictional. */
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict'),cp=require('node:child_process');
const sdk=path.resolve(process.argv[2]),compiler=path.resolve(process.argv[3]);
const root=fs.mkdtempSync(path.join(os.tmpdir(),'ts-origin-check-'));
const home=path.join(root,"home"),app=path.join(home,"app"),outside=path.join(home,"node_modules","undici-types"),local=path.join(app,"node_modules","undici-types");
const put=(f,s)=>{fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,s);};
const results={};
function run(name,want){
 const p=cp.spawnSync(process.execPath,[path.join(__dirname,"source-origin.cjs"),compiler,path.join(app,"tsconfig.json")],{encoding:"utf8",timeout:30000,maxBuffer:16*1024*1024});
 assert.equal(p.status,want,JSON.stringify({name,status:p.status,stderr:p.stderr}));
 const r=JSON.parse(p.stdout);assert.equal(r.source_count,r.admitted_count+r.external_count);
 assert(!p.stdout.includes(root));assert(r.sources.every(x=>/^[a-f0-9]{64}$/.test(x.source_text_sha256)));
 results[name]={exit:p.status,external:name==="physical_link_outside"?r.external_count>0:r.external_count,external_declarations:name==="physical_link_outside"?r.external_declaration_count>0:r.external_declaration_count,
  diagnostics:r.diagnostics,accepted:r.accepted,project_type_loaded:r.sources.some(x=>x.origin==="project"&&x.path==="node_modules/undici-types/index.d.ts")};
 return r;
}
try{
 fs.mkdirSync(path.dirname(path.join(app,"node_modules/openai")),{recursive:true});
 fs.cpSync(sdk,path.join(app,"node_modules/openai"),{recursive:true});
 put(path.join(app,"tsconfig.json"),JSON.stringify({compilerOptions:{strict:true,skipLibCheck:true,module:"nodenext",target:"es2022",types:[]},files:["test.cts"]}));
 const valid='import OpenAI from "openai";\nnew OpenAI({apiKey:"fictional",fetchOptions:{dispatcher:{}}});\n';
 const needsAncestor='import OpenAI from "openai";\nnew OpenAI({apiKey:"fictional",fetchOptions:{parentOnly:"x"}});\n';
 put(path.join(app,"test.cts"),valid);
 const clean=run("clean_project",0);assert.equal(clean.external_count,0);
 put(path.join(outside,"index.d.ts"),"export interface RequestInit { parentOnly: string }");
 const polluted=run("valid_code_external_origin",1);assert.equal(polluted.external_declaration_count,1);assert.deepEqual(polluted.diagnostics,[]);
 assert.equal(clean.sources.find(x=>x.path==="test.cts").source_text_sha256,polluted.sources.find(x=>x.path==="test.cts").source_text_sha256);
 put(path.join(app,"test.cts"),needsAncestor);
 const ancestor=run("ancestor_changes_acceptance",1);assert.deepEqual(ancestor.diagnostics,[]);
 fs.rmSync(outside,{recursive:true});
 const rejected=run("ancestor_removed",1);assert.deepEqual(rejected.diagnostics,[{code:2353,count:1}]);
 put(path.join(local,"index.d.ts"),"export interface RequestInit { parentOnly: string }");
 const localOK=run("local_peer",0);assert.equal(localOK.external_count,0);assert(results.local_peer.project_type_loaded);
 put(path.join(outside,"index.d.ts"),"export interface RequestInit { parentOnly: string }");
 fs.rmSync(local,{recursive:true});fs.symlinkSync(outside,local,process.platform==="win32"?"junction":"dir");
 const linked=run("physical_link_outside",1);assert(linked.external_count>=1);assert(!results.physical_link_outside.project_type_loaded);
 fs.rmSync(local,{recursive:true,force:true});
 const wrong=cp.spawnSync(process.execPath,[path.join(__dirname,"source-origin.cjs"),compiler,path.join(app,"missing.json")],{encoding:"utf8",timeout:30000});
 assert.equal(wrong.status,2);
 console.log(JSON.stringify({cases:results,missing_config_exit:2,checks:Object.keys(results).length+1},null,2));
}finally{fs.rmSync(root,{recursive:true,force:true});}
