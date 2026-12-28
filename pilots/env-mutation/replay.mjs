// Exact pinned formatEnvContent and non-sensitive file-update branch, synthetic files only.
import fs from 'node:fs/promises';
import fsSync from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {stripTypeScriptTypes} from 'node:module';
import {loadDotenv,receipt} from './receipt.mjs';
const [file,pkg]=process.argv.slice(2);
const sha=b=>createHash('sha256').update(b).digest('hex');
const source=await fs.readFile(file,'utf8');
if(sha(source)!=='b1d78eddca8143bc9d92eb6e8e2085397218d75d0f0bbf9e1bc0d27fa355b354')throw Error('source pin mismatch');
const dotenv=loadDotenv(pkg);
const format=source.slice(source.indexOf('function formatEnvContent('),source.indexOf('export async function promptForSetting('));
const branchStart=source.indexOf('  // For non-sensitive settings, we need to read the existing .env file,');
const branchEnd=source.indexOf('\n}\n\ninterface settingsChanges',branchStart);
if(branchStart<0||branchEnd<0||!format.startsWith('function formatEnvContent'))throw Error('extent mismatch');
const wrapper=format+'\nconst update = async (extensionName,scope,workspaceDir,settingToUpdate,newValue,settings)=>{\n'+source.slice(branchStart,branchEnd)+'\n};';
const dir=await fs.mkdtemp(path.join(os.tmpdir(),'cue-env-'));
try {
 const filename=path.join(dir,'synthetic.env');
 const update=new Function('dotenv','fsSync','fs','getEnvFilePath',stripTypeScriptTypes(wrapper)+'\nreturn update;')(dotenv,fsSync,fs,()=>filename);
 const write=async value=>update('fixture','workspace',dir,{envVar:'DEMO_TARGET'},value,[{envVar:'DEMO_TARGET',sensitive:false}]);
 const cases=[];
 const fixtures=[
  ['simple','DEMO_SETTING=plain\n','plain'],
  ['comment','# preserved comment\nDEMO_SETTING=plain\n','plain'],
  ['colour','DEMO_SETTING="#ff8800"\n','#ff8800'],
  ['fragment','DEMO_SETTING="https://example.invalid/#section"\n','https://example.invalid/#section'],
  ['windows_git',"DEMO_SETTING='C:\\Program Files\\Git'\n",'C:\\Program Files\\Git'],
  ['windows_node',"DEMO_SETTING='C:\\Program Files\\nodejs'\n",'C:\\Program Files\\nodejs'],
  ['double_quote',"DEMO_SETTING='He said \"hello\"'\n",'He said "hello"'],
  ['dup','DEMO_SETTING=old\nDEMO_SETTING=new\n','new'],
  ['tab','DEMO_SETTING="a\tb"\n','a\tb'],
  ['crlf','# note\r\nDEMO_SETTING=plain\r\n','plain'],
 ];
 for(const [name,fixture,expected] of fixtures){
  const before=Buffer.from(fixture);
  if(dotenv.parse(before).DEMO_SETTING!==expected)throw Error('fixture interpretation');
  const c={source_sha256:sha(before),start:before.length,end:before.length,target:'DEMO_TARGET',value:'demo'};
  const independentlyAppended=Buffer.concat([before,Buffer.from('DEMO_TARGET=demo\n')]);
  if(!receipt(dotenv,before,independentlyAppended,c).accepted)throw Error('append control');
  await fs.writeFile(filename,before);
  await write('demo');
  const first=await fs.readFile(filename);
  const a=receipt(dotenv,before,first,c);
  let b;
  try{
   await write('demo');
   b=receipt(dotenv,before,await fs.readFile(filename),c);
  }catch{
   b={rejected_by_writer:true,unchanged_since_first:(await fs.readFile(filename)).equals(first)};
  }
  cases.push({name,first:a,second:b});
 }
 for(const [name,value,encoded] of [
  ['new_colour','#ff8800',"'#ff8800'"],['new_fragment','https://example.invalid/#section',"'https://example.invalid/#section'"],
  ['new_windows','C:\\Program Files\\Git',"'C:\\Program Files\\Git'"],['new_plain','demo','demo'],
 ]){
  const before=Buffer.from('DEMO_OTHER=keep\n'),c={source_sha256:sha(before),start:before.length,end:before.length,target:'DEMO_TARGET',value};
  await fs.writeFile(filename,before);await write(value);
  const a=receipt(dotenv,before,await fs.readFile(filename),c);
  const control=receipt(dotenv,before,Buffer.concat([before,Buffer.from('DEMO_TARGET='+encoded+'\n')]),c);
  if(!control.accepted)throw Error('target positive control');
  cases.push({name,first:a,control});
 }
 console.log(JSON.stringify({source_pinned:true,dotenv_version:'17.1.0',cases},null,2));
}finally{await fs.rm(dir,{recursive:true,force:true});}
