/** Exact displayed-type observation identity, not semantic type equivalence. */
export function review(plan,observations) {
  if(typeof plan.version!=="string" || !Array.isArray(plan.cases) ||
     !Array.isArray(plan.schedules) || !Array.isArray(observations) ||
     !plan.cases.length || plan.cases.length>100 || plan.schedules.length>16 || observations.length>1600) throw Error("invalid bounded roster");
  const expected=new Map(),seen=new Map(),differences=[];
  const schedules=new Set(plan.schedules);
  if(!schedules.size||schedules.size!==plan.schedules.length||
     plan.schedules.some(x=>typeof x!=="string"||!x)) throw Error("invalid schedules");
  for(const c of plan.cases) {
    if(typeof c.id!=="string"||!c.id||expected.has(c.id)||!/^[a-f0-9]{64}$/.test(c.source_sha256)) throw Error("invalid case");
    expected.set(c.id,c.source_sha256); seen.set(c.id,new Map());
  }
  for(const row of observations) {
    if(row.version!==plan.version || !expected.has(row.id)||expected.get(row.id)!==row.source_sha256||
       !schedules.has(row.schedule)||typeof row.display!=="string"||row.display.length>4096)
      throw Error("observation source/version/roster mismatch");
    const bucket=seen.get(row.id);if(bucket.has(row.schedule))throw Error("duplicate observation");
    bucket.set(row.schedule,row.display);
  }
  for(const [id,group] of seen) {
    const missing=plan.schedules.filter(s=>!group.has(s));
    if(missing.length) differences.push({id,missing,displays:null});
    else if(new Set(group.values()).size!==1)
      differences.push({id,missing:[],displays:plan.schedules.map(s=>[s,group.get(s)])});
  }
  return {matched:differences.length===0,cases:expected.size,observations:observations.length,differences};
}
