import {fileURLToPath} from "node:url";
import {readFile} from "node:fs/promises";
import {assertNoAncestorModules} from "./isolation.mjs";
import {review} from "./receipt.mjs";
const here=fileURLToPath(new URL(".",import.meta.url));
assertNoAncestorModules(here);
const aliases={"0.18.0":"agents-old","0.25.0":"agents-new"};
const version=process.argv[2];
if(!Object.hasOwn(aliases,version))throw Error("select pinned SDK 0.18.0 or 0.25.0");
const alias=aliases[version];
const pkg=JSON.parse(await readFile(new URL("node_modules/"+alias+"/package.json",import.meta.url),"utf8"));
if(pkg.version!==version)throw Error("installed SDK version differs");
const sdk=await import(alias);
sdk.setTracingDisabled(true);
const {Agent,MemorySession,OpenAIResponsesCompactionSession,run,Usage}=sdk;
async function trial({replay,rewrap,filtered,identity,oneTurn}) {
  let turn=0;
  const users=[],counts=[],visibleUsers=[],compactions=[];
  const model={getResponse:async req=>{
    counts.push(Array.isArray(req.input)?req.input.length:1);
    visibleUsers.push(Array.isArray(req.input)?req.input.filter(item=>item.role==="user").length:1);
    return {usage:new Usage(),responseId:"resp_"+turn,
      output:[{type:"message",role:"assistant",id:"msg_"+turn,status:"completed",content:[{type:"output_text",text:"fixture answer"}]}]};
  }};
  const client={responses:{compact:async()=>{compactions.push(turn);
    return {output:[...users.map(text=>({type:"message",role:"user",content:[{type:"input_text",text}]})),
      {type:"compaction",id:"cmp_"+turn,encrypted_content:"fictional"}]};}}};
  const backing=new MemorySession();
  const wrap=()=>new OpenAIResponsesCompactionSession({client,underlyingSession:backing,...(replay?{replayRetainedUserMessages:true}:{})});
  let session=wrap();
  const agent=new Agent({name:"fixture-agent",model});
  const filter=(history,newItems)=>[...history.filter((item,index)=>index!==1),...newItems];
  for(turn=1;turn<=36;turn++){
    if(rewrap)session=wrap();
    const text="Fictional turn "+turn;users.push(text);
    await run(agent,text,{session,...((filtered||identity)&&turn>=11&&(!oneTurn||turn===oneTurn)?{sessionInputCallback:identity?(history,newItems)=>[...history,...newItems]:filter}:{})});
  }
  return {compactions,first_input:counts[0],last_input:counts.at(-1),max_input:Math.max(...counts),stored_items:(await backing.getItems()).length,receipt:review({turns:36,maximumItems:24,everyTurns:10},{modelInput:counts,visibleUsers,compacted:compactions})};
}
const rows={};
for(const [name,r] of Object.entries({baseline:{},retained:{replay:true},rewrapper:{replay:true,rewrap:true},filtered:{filtered:true},retained_identity:{replay:true,identity:true},retained_filtered:{replay:true,filtered:true},identity_once_20:{replay:true,identity:true,oneTurn:20},identity_once_11:{replay:true,identity:true,oneTurn:11},filtered_once_20:{replay:true,filtered:true,oneTurn:20}})) {
 rows[name]=await trial(r)
}
if(pkg.version==="0.25.0" && (rows.retained.compactions.length!==3||rows.retained_identity.compactions.length!==1||rows.retained_filtered.compactions.length!==1||JSON.stringify(rows.identity_once_20.compactions)!=="[10,21,31]"||JSON.stringify(rows.identity_once_11.compactions)!=="[10,20,30]"||JSON.stringify(rows.filtered_once_20.compactions)!=="[10,21,31]"))throw Error("unexpected callback behavior");
console.log(JSON.stringify({version:pkg.version,rows},null,2));
