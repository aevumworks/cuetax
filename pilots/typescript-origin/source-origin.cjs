/* Read-only selected TypeScript program source-origin receipt. Not a sandbox. */
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const digest=x=>crypto.createHash("sha256").update(x,"utf8").digest("hex");
function relative(root,child){
 const p=path.relative(root,child);
 return p&&p!==".."&&!p.startsWith(".."+path.sep)&&!path.isAbsolute(p)?p.split(path.sep).join("/"):null;
}
function capture(compilerPackage,config,observeExternal){
 const compilerRoot=fs.realpathSync(compilerPackage),lib=fs.realpathSync(path.join(compilerRoot,"lib"));
 const ts=require(path.join(lib,"typescript.js"));
 const cfg=fs.realpathSync(config),project=path.dirname(cfg);
 const read=ts.readConfigFile(cfg,ts.sys.readFile);
 if(read.error)throw Error("config unavailable");
 const resolved=ts.parseJsonConfigFileContent(read.config,ts.sys,project,undefined,cfg);
 if(resolved.errors.length||resolved.projectReferences?.length||!resolved.fileNames.length)throw Error("unsupported or invalid selected config");
 const program=ts.createProgram(resolved.fileNames,{...resolved.options,noEmit:true});
 const sources=program.getSourceFiles();
 if(sources.length>10000)throw Error("source result budget");
 const admitted=[],outside=[],seen=new Set();
 for(const s of sources){
  const physical=fs.realpathSync(s.fileName);
  const local=relative(project,physical),compilerLib=relative(lib,physical);
  let origin,rel;
  const defaultLibrary=program.isSourceFileDefaultLibrary(s);
  if(compilerLib&&defaultLibrary&&/^lib(?:\..+)?\.d\.ts$/.test(compilerLib)){origin="compiler_lib";rel=compilerLib;}
  else if(local){origin="project";rel=local;}
  else{
   outside.push({declaration:s.isDeclarationFile,defaultLibrary,inCompilerLib:!!compilerLib});
   // Optional internal observer for locally generated fixtures only; CLI never emits external paths.
   if(observeExternal)observeExternal({physical,logical:s.fileName,defaultLibrary,inCompilerLib:!!compilerLib});
   continue;
  }
  const key=origin+":"+rel;if(seen.has(key))throw Error("ambiguous source identity");seen.add(key);
  admitted.push({origin,path:rel,source_text_sha256:digest(s.text),declaration:s.isDeclarationFile});
 }
 admitted.sort((a,b)=>a.origin<b.origin?-1:a.origin>b.origin?1:a.path<b.path?-1:a.path>b.path?1:0);
 const codes={};for(const d of ts.getPreEmitDiagnostics(program))codes[d.code]=(codes[d.code]??0)+1;
 const diagnostics=Object.entries(codes).map(([code,count])=>({code:Number(code),count})).sort((a,b)=>a.code-b.code);
 return {typescript:ts.version,source_count:sources.length,admitted_count:admitted.length,
         external_count:outside.length,external_declaration_count:outside.filter(x=>x.declaration).length,
         external_default_library_count:outside.filter(x=>x.defaultLibrary).length,
         external_within_compiler_lib_count:outside.filter(x=>x.inCompilerLib).length,
         diagnostics,accepted:outside.length===0&&diagnostics.length===0,sources:admitted,
         scope:"selected program source text and physical file origin; not complete compiler input, sandbox or build"};
}
module.exports={capture,relative};
if(require.main===module){
 try{
  if(process.argv.length!==4)throw Error("usage");
  const result=capture(process.argv[2],process.argv[3]);console.log(JSON.stringify(result,null,2));process.exitCode=result.accepted?0:1;
 }catch{console.error("TypeScript source-origin evidence unavailable");process.exitCode=2;}
}
