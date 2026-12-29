/** Native Gemini CLI flat import order and depth-interaction calibration. */
import fs from 'node:fs/promises';
import {stripTypeScriptTypes,createRequire,syncBuiltinESMExports} from 'node:module';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import os from 'node:os';
import path from 'node:path';
const pins={memoryImportProcessor:'27d10c72f71f22beff20c6886fcc75943f01ac5808920095488f3a6d5247f525',
 paths:'07bb24ef1f2aff1d3e1149c7d3a9e742782579068025ccc3a7a37c620f86ac76',
 debugLogger:'7d60d5a4094fc50815eb59fd66eebb17b67105554995ba0563e1566e3b5577b9'};
// Never inherit a caller-configured debug log destination into this fixture.
delete process.env.GEMINI_DEBUG_LOG_FILE;
const input=path.resolve(process.argv[2]);
const source={};
for(const name of Object.keys(pins)){
 const bytes=await fs.readFile(path.join(input,name+'.ts'));
 if(createHash('sha256').update(bytes).digest('hex')!==pins[name])throw Error('pinned source differs');
 source[name]=bytes.toString('utf8');
}
const work=await fs.mkdtemp(path.join(os.tmpdir(),'gemini-flat-native-'));
try {
const names=['memoryImportProcessor','paths','debugLogger'];
const original=source.memoryImportProcessor;
const reverse='for (let i = imports.length - 1; i >= 0; i--)';
const forward='for (let i = 0; i < imports.length; i++)';
function replace(s,a,b){if(s.split(a).length!==2)throw Error('anchor');return s.replace(a,b)}
const sourceOrder=replace(original,reverse,forward);
const depth=replace(sourceOrder,'      // Normalize the file path to ensure consistent comparison','      if (depth > importState.maxDepth) return;\n      // Normalize the file path to ensure consistent comparison');
const revisiting=replace(replace(depth,'    const processedFiles = new Set<string>();','    const processedFiles = new Map<string, number>();'),'      // Skip if already processed\n      if (processedFiles.has(normalizedPath)) return;\n\n      // Mark as processed before processing to prevent infinite recursion\n      processedFiles.add(normalizedPath);\n\n      // Add this file to the flat list\n      flatFiles.push({ path: normalizedPath, content: fileContent });','      const previousDepth = processedFiles.get(normalizedPath);\n      if (previousDepth !== undefined && previousDepth <= depth) return;\n      processedFiles.set(normalizedPath, depth);\n      if (previousDepth === undefined) flatFiles.push({ path: normalizedPath, content: fileContent });');
const candidate=replace(revisiting,'        if (processedFiles.has(normalizedFullPath)) continue;','        if (processedFiles.has(normalizedFullPath) && processedFiles.get(normalizedFullPath)! <= depth + 1) continue;');
const earlyBound=replace(candidate,'      // Find imports in this file','      if (depth === importState.maxDepth) return;\n      // Find imports in this file');
const cached=replace(replace(earlyBound,'    const processedFiles = new Map<string, number>();','    const processedFiles = new Map<string, number>();\n    const snapshots = new Map<string,string>();'),
'          await fs.access(fullPath);\n          const importedContent = await fs.readFile(fullPath, \'utf-8\');',
'          let importedContent = snapshots.get(normalizedFullPath);\n          if (importedContent === undefined) {\n            await fs.access(fullPath);\n            importedContent = await fs.readFile(fullPath, \'utf-8\');\n            snapshots.set(normalizedFullPath, importedContent);\n          }');
for (const [mode,src] of Object.entries({original,sourceOrder,depth,candidate,earlyBound,cached})){
 const dir=path.join(work,mode);await fs.mkdir(dir);await fs.writeFile(path.join(dir,'package.json'),'{"type":"module"}');
 for(const name of names){
  const ts=name==='memoryImportProcessor'?src:source[name];
  await fs.writeFile(path.join(dir,name+'.js'),stripTypeScriptTypes(ts,{mode:'transform'}));
 }
}

const modes=['original','sourceOrder','depth','candidate','earlyBound','cached'];
const graphs=[
 {name:'diamond-deep-first', graph:{root:['deep','shared'],deep:['middle'],middle:['shared'],shared:['leaf'],leaf:[]}},
 {name:'diamond-shallow-first',graph:{root:['shared','deep'],deep:['middle'],middle:['shared'],shared:['leaf'],leaf:[]}},
 {name:'cycle',graph:{root:['deep','shared'],deep:['middle'],middle:['shared'],shared:['leaf'],leaf:['deep']}},
 {name:'simple',graph:{root:['a','b','c'],a:[],b:[],c:[]}}
];
function oracle(g,max){
 const q=[['root',0]],best=new Map();
 while(q.length){const [n,d]=q.shift();if(d>max||(best.has(n)&&best.get(n)<=d))continue;
  best.set(n,d);for(const x of g[n])q.push([x,d+1]);}
 return [...best.keys()].sort()
}
const out=[];
const req=createRequire(import.meta.url);const mutableFs=req('node:fs/promises');
const originalRead=mutableFs.readFile;
let fixtureRoot=null, reads=[];
mutableFs.readFile=async function(file,...args){
 if (fixtureRoot && typeof file==='string' && path.dirname(file)===fixtureRoot)reads.push(path.basename(file,'.md'));
 return originalRead(file,...args);
};
syncBuiltinESMExports();
try {
for (const {name,graph} of graphs){
 const root=await fs.mkdtemp(path.join(os.tmpdir(),'gemini-flat-fixture-'));
 try {
  for(const [file,imports] of Object.entries(graph))await fs.writeFile(path.join(root,file+'.md'),'CONTENT-'+file+'\n'+imports.map(x=>'@./'+x+'.md').join('\n')+'\n');
  const rootFile=path.join(root,'root.md');const content=await fs.readFile(rootFile,'utf8');
  for(const maxDepth of [1,2,3,4,5]){
   const expected=oracle(graph,maxDepth);
   for (const mode of modes){
    const {processImports}=await import(pathToFileURL(path.join(work,mode,'memoryImportProcessor.js')).href);
    fixtureRoot=root;reads=[];
    const result=await processImports(content,root,false,{processedFiles:new Set(),maxDepth,currentDepth:0,currentFile:rootFile},root,'flat',[]);
    fixtureRoot=null;
    const readRoster=reads.slice();
    const order=[...result.content.matchAll(/^CONTENT-([a-z-]+)$/gm)].map(m=>m[1]);
    const exact=JSON.stringify([...new Set(order)].sort())===JSON.stringify(expected);
    if (new Set(order).size!==order.length)throw Error('repeated file');
    if(['candidate','earlyBound','cached'].includes(mode)&&!exact)throw Error('candidate missed oracle');
    out.push({name,maxDepth,mode,order,expected,exact,graph,reads:readRoster,read_count:readRoster.length,unique_reads:new Set(readRoster).size,read_not_emitted:[...new Set(readRoster)].filter(x=>!order.includes(x)).sort()})
   }
  }
 }finally{await fs.rm(root,{recursive:true,force:true});}
}
}finally{fixtureRoot=null;mutableFs.readFile=originalRead;syncBuiltinESMExports();}
console.log(JSON.stringify({source_sha256:pins,rows:out},null,2))
}finally{await fs.rm(work,{recursive:true,force:true});}
