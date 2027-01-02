/** Native independent repeated-matcher comparisons, ordinary local tests only. */
import {StringMatching} from "@vitest/expect";
import pkg from "@vitest/expect/package.json" with {type:"json"};
import {review} from "./matcher_repeat_receipt.mjs";
const fixtures=[
  {pattern:"hello",cases:[["yes","hello"],["no","world"],["long","hello hello"]]},
  {pattern:"^ab",cases:[["yes","abcd"],["no","zab"],["long","ab ab"]]},
  {pattern:"[0-9]+",cases:[["yes","123"],["no","blue"],["long","42 21"]]},
];
let first=null;const rows=[];
for(const {pattern,cases} of fixtures){
 for(const flags of ["","i","g","y","gi"]){
  for(const inverse of [false,true]){
   for(const order of [[0,0,1,0,2,2],[2,0,2,1,0,0]]){
    const approved=cases.map(([id,value])=>({id,matches:new RegExp(pattern,flags).test(value)!==inverse}));
    const repeat=new StringMatching(new RegExp(pattern,flags),inverse);
    const observed=order.map(i=>({id:cases[i][0],matches:repeat.asymmetricMatch(cases[i][1])}));
    const control=order.map(i=>({id:cases[i][0],matches:new StringMatching(new RegExp(pattern,flags),inverse).asymmetricMatch(cases[i][1])}));
    let a=review(approved,observed),b=review(approved,control);
    if(first===null&&!a.matches)first={approved,observed};
    rows.push({pattern,flags,inverse,order,disagreements:a.mismatch_indices.length,inconsistent:a.inconsistent_ids.length,control_matches:b.matches});
   }
  }
 }
}
console.log(JSON.stringify(process.argv.includes("--example")?first:{version:pkg.version,rows},null,2));
