// Narrow diagnostic for generated ASCII markers in ordinary text output.
// Does not parse Markdown, assess rendering, or prove arbitrary JSON identity.
export function sameKeys(rows) {
  if (!Array.isArray(rows) || !rows.length ||
      rows.some(r => !r || typeof r !== 'object' || Array.isArray(r))) return false;
  const first=Object.keys(rows[0]).sort();
  return rows.every(row=>{
    const keys=Object.keys(row).sort();
    return keys.length===first.length && keys.every((k,i)=>k===first[i]);
  });
}

export function coverage(expected, text) {
  if (!Array.isArray(expected) || !expected.length || expected.length>4096 ||
      expected.some(x=>typeof x!=='string'||!/^MARK_[0-9]{4}$/.test(x)) ||
      new Set(expected).size!==expected.length || typeof text!=='string' || text.length>2**20) {
    throw new TypeError('bounded independent unique marker roster and text required');
  }
  const counts=new Map();
  for (const m of text.matchAll(/\bMARK_[0-9]{4}\b/g)) counts.set(m[0],(counts.get(m[0])??0)+1);
  const known=new Set(expected);
  const missing=expected.filter(x=>!counts.has(x)).sort();
  const duplicated=expected.filter(x=>(counts.get(x)??0)>1).sort();
  const extra=[...counts.keys()].filter(x=>!known.has(x)).sort();
  return {matched:!missing.length&&!duplicated.length&&!extra.length,missing,duplicated,extra};
}
