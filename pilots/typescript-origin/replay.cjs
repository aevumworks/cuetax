/* Public SDK declaration resolution; no SDK runtime or API is executed. */
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const args=process.argv.slice(2);
if(args.length!==2)throw Error("usage: node replay.cjs <unpacked OpenAI package> <unpacked TypeScript package>");
const sdk=path.resolve(args[0]),compiler=path.resolve(args[1]),ts=require(path.join(compiler,'lib/typescript.js'));
if(ts.version!=="6.0.3"||JSON.parse(fs.readFileSync(path.join(sdk,'package.json'))).version!=="7.82.1")throw Error("version mismatch");
const canonical=x=>{const v=fs.realpathSync(x);return ts.sys.useCaseSensitiveFileNames?v:v.toLowerCase();};
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const fixture=fs.mkdtempSync(path.join(os.tmpdir(),'ts-input-origin-'));
const home=path.join(fixture,'home'),app=path.join(home,'work','app'),installed=path.join(app,'node_modules','openai');
function put(p,s){fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,s);}
const parent=path.join(home,'node_modules','undici-types','index.d.ts'),local=path.join(app,'node_modules','undici-types','index.d.ts');
const parentText='export interface RequestInit { parentOnly: string }',localText='export interface RequestInit { localOnly: string }';
const originals={};
try{
 fs.cpSync(sdk,installed,{recursive:true});
 for(const ext of ['.d.ts','.d.mts']){
  const f=path.join(installed,'internal','types'+ext);
  originals[ext]=fs.readFileSync(f,'utf8');
 }
 const body='import OpenAI from "openai";\nnew OpenAI({apiKey:"fictional", fetchOptions:{parentOnly:"x"}});\nnew OpenAI({apiKey:"fictional", fetchOptions:{localOnly:"x"}});\nnew OpenAI({apiKey:"fictional", fetchOptions:{dispatcher:{}}});\n';
 for(const mode of ['cts','mts'])put(path.join(app,'test.'+mode),body);
 const opts={noEmit:true,strict:true,skipLibCheck:true,target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.NodeNext,moduleResolution:ts.ModuleResolutionKind.NodeNext,types:[]};
 const cases=[];
 for(const variant of ['original','bare']){
  for(const ext of Object.keys(originals)){
   const orig=originals[ext],updated=variant==='original'?orig:orig.replace(/^type UndiciTypesRequestInit = .*;$/m,"type UndiciTypesRequestInit = NotAny<import('undici-types').RequestInit>;");
   if(variant==='bare'&&orig===updated)throw Error("candidate replacement unavailable");
   put(path.join(installed,'internal','types'+ext),updated);
  }
  for(const placement of ['none','ancestor','local','both']){
   for(const f of [parent,local])fs.rmSync(path.dirname(f),{recursive:true,force:true});
   if(['ancestor','both'].includes(placement)){put(parent,parentText);put(path.join(path.dirname(parent),'package.json'),JSON.stringify({name:'undici-types',version:'0.0.0',types:'index.d.ts'}));}
   if(['local','both'].includes(placement)){put(local,localText);put(path.join(path.dirname(local),'package.json'),JSON.stringify({name:'undici-types',version:'0.0.1',types:'index.d.ts'}));}
   for(const mode of ['cts','mts']){
    const source=path.join(app,'test.'+mode);
    const program=ts.createProgram([source],opts);
    const diagnostics=ts.getPreEmitDiagnostics(program);
    if(diagnostics.some(d=>d.code!==2353||!d.file||canonical(d.file.fileName)!==canonical(source)))throw Error(JSON.stringify(diagnostics.map(d=>d.code)));
    const rejected=diagnostics.map(d=>d.file.getLineAndCharacterOfPosition(d.start).line+1).sort((a,b)=>a-b);
    const admitted=program.getSourceFiles();
    // Unique controlled declaration text identifies the loaded fixture without relying on path spelling.
    const parentFiles=admitted.filter(f=>f.text===parentText),localFiles=admitted.filter(f=>f.text===localText);
    const hasParent=parentFiles.length>0,hasLocal=localFiles.length>0;
    const expectedParent=placement==='ancestor'||(variant==='original'&&placement==='both');
    const expectedLocal=placement==='local'||placement==='both';
    if(hasParent!==expectedParent||hasLocal!==expectedLocal||JSON.stringify(rejected)!==JSON.stringify([...(expectedParent?[]:[2]),...(expectedLocal?[]:[3])]))throw Error(JSON.stringify({variant,placement,mode,rejected,hasParent,hasLocal,
     peerFiles:admitted.filter(f=>f.fileName.includes('undici-types')).map(f=>({name:f.fileName,sha256:sha(f.text)})),
     expectedParentPath:parent,expectedLocalPath:local}));
    cases.push({variant,placement,mode,parent_loaded:hasParent,local_loaded:hasLocal,parent_accepted:!rejected.includes(2),local_accepted:!rejected.includes(3),standard_accepted:!rejected.includes(4)});
   }
  }
 }
 console.log(JSON.stringify({sdk:'7.82.1',typescript:ts.version,source_sha256:sha(body),declaration_sha256:Object.fromEntries(Object.entries(originals).map(([k,v])=>[k,sha(v)])),cases},null,2));
}finally{fs.rmSync(fixture,{recursive:true,force:true});}
