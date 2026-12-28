import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {createHash} from 'node:crypto';
import {stripTypeScriptTypes} from 'node:module';
const source=fs.readFileSync(process.argv[2],'utf8');
const sha=createHash('sha256').update(source).digest('hex');
if(sha!=='dd69be740e6416e32f3857afb5876f78d6a0fa2b8698384eb63aad1f63bc4574')throw Error('wrong source');
const start=source.indexOf('let tempCounter = 0;');
const end=source.indexOf('/**\n * Updates a JSON file',start);
const code=source.slice(start,end);
const Writer=new Function('fs','path',stripTypeScriptTypes(code)+'\nreturn writeAtomicSync;')(fs,path);
process.umask(0o022);
const root=fs.mkdtempSync(path.join(os.tmpdir(),'mutation-fixtures-'));
const digest=x=>createHash('sha256').update(x).digest('hex');
function snap(p){
 try{
  const s=fs.lstatSync(p);
  const type=s.isSymbolicLink()?'symlink':s.isFile()?'file':s.isDirectory()?'dir':'other';
  let content=null, mode=null;
  try {const st=fs.statSync(p);mode=st.mode&0o777;if(st.isFile())content=digest(fs.readFileSync(p));}catch(e){if(e.code!=='ENOENT')throw e;}
  return {type,link:type==='symlink'?fs.readlinkSync(p).replace(root,'$FIXTURE_ROOT'):null,mode,content};
 }catch(e){if(e.code==='ENOENT')return {type:'missing',link:null,mode:null,content:null};throw e;}
}
const cases=[];
for(const kind of ['plain','relative-link','absolute-link','chain','linked-parent','hardlink','dangling','private-mode']){
 const dir=path.join(root,kind);fs.mkdirSync(dir);const target=path.join(dir,'target.json');let entry=path.join(dir,'settings.json');const initial='{"former":1}\n', updated='{"new":2}\n';
 if(kind==='plain'||kind==='private-mode'){entry=target;fs.writeFileSync(entry,initial,{mode:kind==='private-mode'?0o600:0o644});}
 else if(kind==='linked-parent'){fs.mkdirSync(path.join(dir,'real'));fs.symlinkSync('real',path.join(dir,'alias'),'dir');entry=path.join(dir,'alias','target.json');fs.writeFileSync(entry,initial);}
 else if(kind==='dangling'){fs.symlinkSync('target.json',entry);}
 else {fs.writeFileSync(target,initial,{mode:0o600});if(kind==='hardlink')fs.linkSync(target,entry);else if(kind==='chain'){fs.symlinkSync('target.json',path.join(dir,'hop.json'));fs.symlinkSync('hop.json',entry);} else fs.symlinkSync(kind==='absolute-link'?target:'target.json',entry);}
 const actualTarget=kind==='linked-parent'?path.join(dir,'real','target.json'):target;
 const before={entry:snap(entry),target:snap(actualTarget)};
 Writer(entry,updated);
 const after={entry:snap(entry),target:snap(actualTarget)};
 let targetUpdated=after.target.content===digest(updated),entryUpdated=after.entry.content===digest(updated);
 cases.push({kind,before,after,entryUpdated,targetUpdated,entryTypePreserved:before.entry.type===after.entry.type,modePreserved:before.entry.mode===after.entry.mode});
}
console.log(JSON.stringify({source_sha256:sha,umask:'022',node:process.version,isolated_writer:true,cases},null,2));
fs.rmSync(root,{recursive:true,force:true});
