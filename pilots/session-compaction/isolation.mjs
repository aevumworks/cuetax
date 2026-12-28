// Research fixture: refuse ancestor node_modules that could mask omitted deps.
// Not a security sandbox or proof against custom loaders.
import fs from 'node:fs';
import path from 'node:path';
export function assertNoAncestorModules(directory) {
 let at=path.dirname(fs.realpathSync(directory));
 for(;;){
  try { fs.lstatSync(path.join(at,'node_modules')); }
  catch(e){
   if(e.code!=='ENOENT')throw e;
   const next=path.dirname(at);
   if(next===at)return;
   at=next;continue;
  }
  throw Error('Ancestor node_modules can mask missing fixture dependencies: '+at);
 }
}
