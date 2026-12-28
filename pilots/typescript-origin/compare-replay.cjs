/* Real compiler: both tests green, same filenames and counts, different input text. */
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto'),cp=require('node:child_process'),assert=require('node:assert/strict');
const {capture}=require("./source-origin.cjs");
const compiler=path.resolve(process.argv[2]),python=process.argv[3]??"python";
const root=fs.mkdtempSync(path.join(path.dirname(compiler),"ts-compare-"));
const config=path.join(root,"tsconfig.json"),dep=path.join(root,"peer.d.ts"),app=path.join(root,"app.ts"),approved=path.join(root,"approved.json"),observed=path.join(root,"observed.json");
const write=(p,v)=>fs.writeFileSync(p,JSON.stringify(v));
try{
 write(config,{compilerOptions:{target:"ES2022",strict:true,types:[]},files:["app.ts","peer.d.ts"]});
 fs.writeFileSync(app,'const v: Peer = "x";\n');
 fs.writeFileSync(dep,'type Peer = string;\n');
 const a=capture(compiler,config);assert(a.accepted);
 write(approved,a);const pin=crypto.createHash("sha256").update(fs.readFileSync(approved)).digest("hex");
 const out={};
 function check(name,b,code,p=pin){
  write(observed,b);const q=cp.spawnSync(python,["-S","-B",path.join(__dirname,"compare_source_receipt.py"),approved,observed,"--require-approved-sha256",p],{encoding:"utf8",timeout:10000});
  assert.equal(q.status,code,JSON.stringify({name,stderr:q.stderr,stdout:q.stdout}));
  const r=q.stdout?JSON.parse(q.stdout):null;
  out[name]={exit:code,changed:r?.changed_sources.length??null,missing:r?.missing_ordinals.length??null,unexpected:r?.unexpected_sources??null};
  return r;
 }
 check("exact",a,0);
 fs.writeFileSync(dep,'type Peer = "x";\n');const b=capture(compiler,config);
 assert(b.accepted&&a.source_count===b.source_count);
 const changed=check("same_green_different_input",b,1);assert.equal(changed.changed_sources.length,1);
 const aApp=a.sources.find(x=>x.path==="app.ts"),bApp=b.sources.find(x=>x.path==="app.ts");assert.deepEqual(aApp,bApp);
 check("reordered",{...a,sources:[...a.sources].reverse()},0);
 check("wrong_pin",a,2,"0".repeat(64));
 check("changed_version",{...a,typescript:"0.0.0"},1);
 check("duplicate_identity",{...a,sources:[...a.sources.slice(1),a.sources[1]]},2);
 check("unqualified",{...a,external_count:1,external_declaration_count:1,source_count:a.source_count+1,accepted:false},1);
 check("inconsistent_count",{...a,source_count:a.source_count+1},2);
 console.log(JSON.stringify({checks:Object.keys(out).length,both_native_compiles_green:true,same_application_source:true,cases:out},null,2));
}finally{fs.rmSync(root,{recursive:true,force:true});}
