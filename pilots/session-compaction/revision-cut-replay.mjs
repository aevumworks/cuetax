import { DatabaseSync } from 'node:sqlite';
import { createHash } from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {assertNoAncestorModules} from './isolation.mjs';
import {reviewRevisionCut} from './revision-cut-receipt.mjs';
assertNoAncestorModules(fileURLToPath(new URL('.',import.meta.url)));
const sdk=await import('agents-new');
sdk.setTracingDisabled(true);
const {OpenAIResponsesCompactionSession}=sdk;
const code = x => createHash('sha256').update(JSON.stringify(x)).digest('hex');
const user = text => ({type:'message',role:'user',content:[{type:'input_text',text}]});
const answer = text => ({type:'message',role:'assistant',status:'completed',id:'msg_'+text,content:[{type:'output_text',text,annotations:[]}]});
const start=[user('q1'),answer('a1'),user('q2'),answer('a2')];
class SqliteSession {
  constructor() {
    this.db=new DatabaseSync(':memory:');
    this.db.exec('CREATE TABLE revision(n INTEGER NOT NULL); INSERT INTO revision VALUES(0); CREATE TABLE rows(id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT NOT NULL)');
  }
  snapshot(){
    const rows=this.db.prepare('SELECT id,body FROM rows ORDER BY id').all();
    return {revision:this.db.prepare('SELECT n FROM revision').get().n,ids:rows.map(x=>x.id),items:rows.map(x=>JSON.parse(x.body))};
  }
  change(f) {
    this.db.exec('BEGIN IMMEDIATE');
    try {f();this.db.exec('UPDATE revision SET n=n+1; COMMIT');}
    catch(e){this.db.exec('ROLLBACK');throw e;}
  }
  insert(items){const p=this.db.prepare('INSERT INTO rows(body) VALUES(?)');for(const x of items)p.run(JSON.stringify(x));}
  async getSessionId(){return 'fictional';}
  async getItems(limit){const items=this.snapshot().items;return limit==null?items:items.slice(Math.max(0,items.length-limit));}
  async addItems(items){if(items.length)this.change(()=>this.insert(items));}
  async clearSession(){this.change(()=>this.db.exec('DELETE FROM rows'));}
  async popItem(){const rows=this.snapshot();const id=rows.ids.at(-1);if(id!==undefined)this.change(()=>this.db.prepare('DELETE FROM rows WHERE id=?').run(id));return rows.items.at(-1);}
  mutate(mode){
    if(mode==='unchanged')return;
    this.change(()=>{
      if(mode==='expire'){this.db.exec('DELETE FROM rows WHERE id=1');}
      else if(mode==='append'){this.insert([user('q3')]);}
      else if(mode==='edit'){this.db.prepare('UPDATE rows SET body=? WHERE id=1').run(JSON.stringify(user('q1-edited')));}
      else if(mode==='equal-renewal'){
        // Delete all rows and reinsert the same values under fresh row identities.
        const items=this.snapshot().items;
        this.db.exec('DELETE FROM rows');this.insert(items);
      } else throw Error('unknown mutation');
    });
  }
  replaceIfRevision(revision,output){
    this.db.exec('BEGIN IMMEDIATE');
    try {
      if(this.snapshot().revision!==revision){this.db.exec('ROLLBACK');return false;}
      this.db.exec('DELETE FROM rows');this.insert(output);
      this.db.exec('UPDATE revision SET n=n+1; COMMIT');return true;
    } catch(e){this.db.exec('ROLLBACK');throw e;}
  }
  close(){this.db.close();}
}
const usage={input_tokens:7,output_tokens:2,total_tokens:9};
function output(items){return [...items.filter(x=>x.role==='user'),{type:'compaction',id:'cmp_demo',encrypted_content:'fictional'}]}
function project(s){return {revision:s.revision,ids:s.ids,contentSha256:code(s.items),users:s.items.filter(x=>x.role==='user').map(x=>x.content[0].text),types:s.items.map(x=>x.type)}}
async function run(mode,path){
  const db=new SqliteSession();
  await db.addItems(start);
  const before=db.snapshot();
  let atResponse,compactOutput,calls=0,returned,saved;
  if(path==='native'){
    const compact=async({input})=>{
      calls++;db.mutate(mode);atResponse=db.snapshot();compactOutput=output(input);
      return {output:compactOutput,usage};
    };
    const session=new OpenAIResponsesCompactionSession({underlyingSession:db,compactionMode:'input',client:{responses:{compact}}});
    returned=await session.runCompaction({force:true});
    saved=true;
  }else{
    // Independent storage-layer control, not an SDK patch.
    calls++; compactOutput=output(before.items); db.mutate(mode);atResponse=db.snapshot();
    saved=db.replaceIfRevision(before.revision,compactOutput);
    returned={usage};
  }
  const after=db.snapshot();
  db.close();
  const sameContent=code(before.items)===code(atResponse.items);
  const unchangedRevision=before.revision===atResponse.revision;
  const evidence={before:project(before),atResponse:project(atResponse),after:project(after),candidateSha256:code(compactOutput)};
  const u=returned?.usage;
  const reportedUsage={input:u?.inputTokens??u?.input_tokens,output:u?.outputTokens??u?.output_tokens,total:u?.totalTokens??u?.total_tokens};
  if(JSON.stringify(reportedUsage)!==JSON.stringify({input:7,output:2,total:9}))throw Error('usage control differs');
  const verdict=reviewRevisionCut(evidence);
  return {mode,path,calls,saved,sameContent,unchangedRevision,...evidence,reportedUsage,verdict};
}
const rows=[];
for(const mode of ['unchanged','expire','append','edit','equal-renewal'])
  for(const path of ['native','revision-cas'])rows.push(await run(mode,path));
for(const row of rows){
  if(row.verdict.matched!==(row.path==='revision-cas'||row.mode==='unchanged'))throw Error('native/control outcome differs');
  if(row.mode==='equal-renewal'&&(!row.sameContent||row.unchangedRevision))throw Error('equal content generation boundary absent');
}
console.log(JSON.stringify(rows,null,2));
