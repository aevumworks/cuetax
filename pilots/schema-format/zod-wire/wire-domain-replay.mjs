import {z} from "zod/v4";
import OpenAI from "openai";
import {readFileSync} from "node:fs";
import {wireDomain} from "./wire_domain.mjs";

const specs={
 pipe:[z.enum(["3","5"]),z.string().pipe(z.coerce.number())],
 transform:[z.enum(["3","5"]),z.string().transform(Number).pipe(z.number())],
 boolean:[z.enum(["true","false"]),z.stringbool()],
 codec:[z.enum(["3","5"]),z.codec(z.string(),z.number(),{decode:Number,encode:String})],
 date:[z.enum(["2026-01-01T00:00:00Z","2027-01-01T00:00:00Z"]),z.codec(z.iso.datetime(),z.date(),{decode:s=>new Date(s),encode:d=>d.toISOString()})],
 default_required:[z.string(),z.string().default("x")],
 nested_required:[z.object({code:z.enum(["3","5"]),name:z.string()}),
                  z.object({code:z.string().pipe(z.coerce.number()),name:z.string().default("x")})],
 broad_control:[z.string(),z.string().pipe(z.coerce.number())]
};
const samples=[
 ["string-three",{value:"3"}],["string-five",{value:"5"}],["number-three",{value:3}],
 ["string-true",{value:"true"}],["string-false",{value:"false"}],["boolean-true",{value:true}],
 ["iso-date",{value:"2026-01-01T00:00:00Z"}],["iso-date2",{value:"2027-01-01T00:00:00Z"}],
 ["null",{value:null}],["missing",{}],["nested-string",{value:{code:"3",name:"a"}}],
 ["nested-number",{value:{code:3,name:"a"}}],["nested-default",{value:{code:"3"}}]
];
const records=[],domainRejects=[];
for(const [fixture,[wire,domain]] of Object.entries(specs)){
    const contract=wireDomain({name:"wire_test",wire:z.object({value:wire}),domain:z.object({value:domain})});
    for(const [helper,schema] of Object.entries(contract.schemas)){
        const probes=samples.map(([id,value])=>{
            const r=contract.decode(helper,JSON.stringify(value));
            if(!r.accepted&&r.stage==="domain")domainRejects.push({fixture,helper,id});
            return {id,value,parser_accepts:r.accepted};
        });
        records.push({fixture,helper,schema,probes});
    }
}
const wire=[];
for(const value of [3,"3","true"]){
    const contract=wireDomain({name:"quantity",wire:z.object({quantity:z.enum(["3","5"])}),
        domain:z.object({quantity:z.string().pipe(z.coerce.number())})});
    let seen;
    const client=new OpenAI({apiKey:"local-fixture",maxRetries:0,fetch:async(_url,init)=>{
        seen=JSON.parse(init.body).response_format.json_schema.schema.properties.quantity;
        return Response.json({id:"c",object:"chat.completion",created:0,model:"m",choices:[
            {index:0,finish_reason:"stop",logprobs:null,message:{role:"assistant",content:JSON.stringify({quantity:value}),refusal:null}}]});
    }});
    try {
        const res=await client.chat.completions.parse({model:"m",messages:[{role:"user",content:"x"}],response_format:contract.helpers.response});
        const raw=res.choices[0].message.parsed;
        wire.push({value,declared:seen,parser_accepts:true,wire_value:raw.quantity,
                   domain_value:contract.convertParsed(raw).quantity});
    } catch(error){wire.push({value,declared:seen,parser_accepts:false,error:error.constructor.name});}
}
console.log(JSON.stringify({openai:JSON.parse(readFileSync(new URL("./node_modules/openai/package.json",import.meta.url))).version,
    zod:JSON.parse(readFileSync(new URL("./node_modules/zod/package.json",import.meta.url))).version,
    records,wire,domainRejects},null,2));
