import {readFileSync} from "node:fs";
import {z} from 'zod/v4';
import OpenAI from 'openai';
import {zodResponseFormat,zodTextFormat,zodFunction,zodResponsesFunction,zodRealtimeFunction} from 'openai/helpers/zod';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const fixtures={
 plain:z.string(),
 pipe:z.string().pipe(z.coerce.number()),
 transform:z.string().transform(Number).pipe(z.number()),
 stringbool:z.stringbool(),
 codec:z.codec(z.string(),z.number(),{decode:Number,encode:String}),
 date:z.codec(z.iso.datetime(),z.date(),{decode:s=>new Date(s),encode:d=>d.toISOString()}),
 default:z.string().default("x"),
 strict_nested:z.object({code:z.string().pipe(z.coerce.number()),name:z.string().default("x")})
};
const make={
 response:s=>{const x=zodResponseFormat(s,"test");return [x.json_schema.schema,x.$parseRaw]},
 text:s=>{const x=zodTextFormat(s,"test");return [x.schema,x.$parseRaw]},
 function:s=>{const x=zodFunction({name:"test",parameters:s});return [x.function.parameters,x.$parseRaw]},
 responses_function:s=>{const x=zodResponsesFunction({name:"test",parameters:s});return [x.parameters,x.$parseRaw]},
 realtime:s=>{const x=zodRealtimeFunction({name:"test",parameters:s});return [x.parameters,raw=>s.parse(JSON.parse(raw))]}
};
const samples=[{id:"string-three",value:{value:"3"}},{id:"number-three",value:{value:3}},
 {id:"string-true",value:{value:"true"}},{id:"boolean-true",value:{value:true}},
 {id:"iso-date",value:{value:"2026-01-01T00:00:00Z"}},{id:"null",value:{value:null}},
 {id:"missing",value:{}},{id:"nested-string",value:{value:{code:"3",name:"a"}}},
 {id:"nested-number",value:{value:{code:3,name:"a"}}},{id:"nested-default",value:{value:{code:"3"}}}];
const records=[];
for(const [fixture,v] of Object.entries(fixtures)){
 const s=z.object({value:v});
 for(const [helper,build] of Object.entries(make)){
  try{
   const [schema,parse]=build(s);
   const probes=samples.map(({id,value})=>{try{parse(JSON.stringify(value));return {id,value,parser_accepts:true}}catch{return {id,value,parser_accepts:false}}});
   records.push({fixture,helper,schema,probes});
  }catch(e){records.push({fixture,helper,construction_error:e.constructor.name});}
 }
 const input=z.toJSONSchema(s,{target:"draft-7",io:"input"});
 records.push({fixture,helper:"explicit_input_schema",schema:input,probes:samples.map(({id,value})=>({id,value,parser_accepts:s.safeParse(value).success}))});
}
const wire=[];
for(const value of [3,"3"]){
 const schema=z.object({quantity:z.string().pipe(z.coerce.number())});
 const f=zodResponseFormat(schema,"quantity");
 let seen;
 const client=new OpenAI({apiKey:"invented-test-key",maxRetries:0,fetch:async (_url,init)=>{
  seen=JSON.parse(init.body).response_format.json_schema.schema.properties.quantity.type;
  return Response.json({id:"c",object:"chat.completion",created:0,model:"m",
   choices:[{index:0,finish_reason:"stop",logprobs:null,message:{role:"assistant",content:JSON.stringify({quantity:value}),refusal:null}}]});
 }});
 try{const out=await client.chat.completions.parse({model:"m",messages:[{role:"user",content:"x"}],response_format:f});wire.push({value,declared:seen,parser_accepts:true,parsed:out.choices[0].message.parsed.quantity});}
 catch(e){wire.push({value,declared:seen,parser_accepts:false,error:e.constructor.name});}
}
console.log(JSON.stringify({openai:JSON.parse(readFileSync(new URL("./node_modules/openai/package.json",import.meta.url))).version,zod:require("zod/package.json").version,records,wire},null,2));
