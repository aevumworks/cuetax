import {fileURLToPath} from 'node:url';
import {assertNoAncestorModules} from './isolation.mjs';
assertNoAncestorModules(fileURLToPath(new URL('.',import.meta.url)));
const old=await import('agents-old');
const current=await import('agents-new');
async function trial(sdk,version,mode,retain=-1) {
  sdk.setTracingDisabled(true);
  let turn=0;
  const users=[], compacted=[], modelInput=[], visibleUsers=[];
  const model={
    getResponse: async request=>{
      const input=request.input;
      modelInput.push(Array.isArray(input)?input.length:1);
      visibleUsers.push(Array.isArray(input)?input.filter(item=>item.role==="user").length:1);
      return {usage:new sdk.Usage(),responseId:'resp_'+turn,output:[{type:'message',role:'assistant',id:'msg_'+turn,status:'completed',content:[{type:'output_text',text:'ok'}]}]};
    },
  };
  const client={responses:{compact:async()=>{
    compacted.push(turn);
    return {output:[...(retain===0?[]:retain<0?users:users.slice(-retain)).map(text=>({type:'message',role:'user',content:[{type:'input_text',text}]})),{type:'compaction',id:'cmp_'+turn,encrypted_content:'opaque'}]};
  }}};
  const underlyingSession=new sdk.MemorySession();
  const make=()=>new sdk.OpenAIResponsesCompactionSession({client,underlyingSession,...(mode==='default'?{}:{replayRetainedUserMessages:true})});
  const session=make(),agent=new sdk.Agent({name:'fixture',model});
  for(turn=1;turn<=60;turn++){
    users.push('question '+turn);
    await sdk.run(agent,'question '+turn,{session:mode==='recreate'?make():session});
  }
  return {version,mode,retain,compacted,modelInput,visibleUsers,totalInputItems:modelInput.reduce((a,b)=>a+b,0),storedItems:(await underlyingSession.getItems()).length};
}
for(const [sdk,version,mode,retain] of [[old,'0.18.0','default'],[current,'0.25.0','default'],[current,'0.25.0','replay'],[current,'0.25.0','recreate'],[current,'0.25.0','default',0],[current,'0.25.0','default',3],[current,'0.25.0','replay',3],[current,'0.25.0','recreate',0]]) console.log(JSON.stringify(await trial(sdk,version,mode,retain)));
