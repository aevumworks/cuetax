const ts=require("typescript"),fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const revision="65067659da4db7a7f354379b7aa118b3cf2b749a";
if(process.argv.length!==3)throw Error("Usage: node study.cjs /path/to/pinned/gemini-cli");
const repo=path.resolve(process.argv[2]);
assert.equal(ts.version,"5.9.3","Use the pinned TypeScript version");
assert.equal(execFileSync("git",["-C",repo,"rev-parse","HEAD"],{encoding:"utf8"}).trim(),revision);
for(const args of [["diff","--quiet"],["diff","--cached","--quiet"]])execFileSync("git",["-C",repo,...args]);
const rel="packages/core/src/tools/";
const root=path.join(repo,rel);
const files=execFileSync("git",["-C",repo,"ls-files","-z","--",rel],{encoding:"utf8"}).split("\0").filter(x=>x.startsWith(rel)).map(x=>x.slice(rel.length)).filter(x=>!x.includes("/")&&x.endsWith(".ts")&&!/\.(test|spec|d)\.ts$/.test(x)).sort();
const stats={files:files.length,targets:0,astBytes:0,wholeFileBytes:0,windows:{}};
for(const radius of [10,25,50,100])stats.windows[radius]={complete:0,totalBytes:0,completeBytes:0,astBytesForComplete:0,clippedStart:0,clippedEnd:0};
const lengths=[];
for(const file of files){
 const text=fs.readFileSync(path.join(root,file),"utf8"),sf=ts.createSourceFile(file,text,ts.ScriptTarget.Latest,true);
 assert.equal(sf.parseDiagnostics.length,0,file);
 const starts=sf.getLineStarts();
 function walk(n){
  const method=ts.isMethodDeclaration(n)||ts.isGetAccessorDeclaration(n)||ts.isSetAccessorDeclaration(n);
  if((ts.isFunctionDeclaration(n)||method)&&n.name&&n.body&&ts.isIdentifier(n.name)){
   const start=n.getStart(sf,true),end=n.getEnd(),anchor=n.name.getStart(sf);
   assert(start<=anchor&&anchor<end);
   const ss=text.slice(start,end),anchorLine=sf.getLineAndCharacterOfPosition(anchor).line;
   const first=sf.getLineAndCharacterOfPosition(start).line,last=sf.getLineAndCharacterOfPosition(end-1).line;
   const body=Buffer.byteLength(ss);
   const wrapper=method?"class C {\n"+ss+"\n}":ss;
   assert.equal(ts.createSourceFile("snippet.ts",wrapper,ts.ScriptTarget.Latest,true).parseDiagnostics.length,0,`${file}:${first+1}`);
   stats.targets++;stats.astBytes+=body;stats.wholeFileBytes+=Buffer.byteLength(text);lengths.push(last-first+1);
   for(const radius of [10,25,50,100]){
    const w=stats.windows[radius],lo=starts[Math.max(0,anchorLine-radius)],hi=starts[Math.min(starts.length,anchorLine+radius+1)]??text.length;
    const bytes=Buffer.byteLength(text.slice(lo,hi));w.totalBytes+=bytes;
    if(lo>start)w.clippedStart++;if(hi<end)w.clippedEnd++;
    if(lo<=start&&hi>=end){w.complete++;w.completeBytes+=bytes;w.astBytesForComplete+=body;}
   }
  }
  ts.forEachChild(n,walk)
 }
 walk(sf);
}
lengths.sort((a,b)=>a-b);stats.lengthLines={min:lengths[0],median:lengths[Math.floor(lengths.length/2)],p90:lengths[Math.floor(lengths.length*0.9)],max:lengths.at(-1)};
console.log(JSON.stringify(stats,null,2));
