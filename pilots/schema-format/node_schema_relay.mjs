// Actual Node serialization of fictional archived schema strings, no requests.
import fs from 'node:fs';
const inputs = JSON.parse(fs.readFileSync(0, 'utf8'));
const supported = typeof JSON.rawJSON === 'function' &&
  JSON.parse('9007199254740993', (_k, _v, c) => c?.source) === '9007199254740993';
const ordinary = s => JSON.stringify(JSON.parse(s));
const awareParse = s => JSON.parse(s, (_k,v,c) =>
  typeof v === 'number' && typeof c?.source === 'string' ? JSON.rawJSON(c.source) : v);
const aware = s => JSON.stringify(awareParse(s));
if (!supported) throw new Error('native source-aware roundtrip unavailable');
const parameter = v => v[0].tools.add[0].definition.parameters;
const bytes = s => Buffer.from(s,'utf8').toString('base64');
const results=inputs.map(({id,wire,withMaximum})=>{
  const first=aware(wire);
  const routes={archived:wire,ordinary:ordinary(wire),aware:first,
    aware_then_ordinary:ordinary(first),two_aware:aware(first)};
  if(withMaximum){
    const spread=awareParse(wire);
    const p=parameter(spread).properties.id;
    p.maximum={...p.maximum}; // wrapper copy is not raw numeric serialization
    routes.spread=JSON.stringify(spread);
    const omitted=awareParse(wire);
    delete omitted[0].tools.add[0].definition.parameters;
    routes.omitted=JSON.stringify(omitted);
    const nulled=awareParse(wire);
    nulled[0].tools.add[0].definition.parameters=null;
    routes.null=JSON.stringify(nulled);
  }
  return {id,routes:Object.fromEntries(Object.entries(routes).map(([k,v])=>[k,bytes(v)]))};
});
console.log(JSON.stringify({node:process.version,sourceAware:supported,results,
  defaultEquality:JSON.parse('9007199254740992')===JSON.parse('9007199254740993')}));
