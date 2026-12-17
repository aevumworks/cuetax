import assert from 'node:assert/strict';
import { cpSync, mkdirSync, symlinkSync, writeFileSync } from 'node:fs';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import test from 'node:test';
import { baseline, build, calibrate, expected, grade, readSnapshot } from './bench.mjs';

test('the pinned baseline exactly reconstructs the original published HTML', () => {
  const files = baseline();
  assert.equal(build(files), files['docs/index.html']);
});

test('both tasks qualify all eight synthetic outcomes', () => {
  const r = calibrate();
  assert.deepEqual(r.map(x => x.pass), [false,false,false,true,false,false,true,false]);
  assert.deepEqual(r[1].issues, [{ code: 'STALE_BUNDLE', path: 'docs/index.html' }]);
  assert.deepEqual(r[2].issues, [{ code: 'LABEL_REQUIRED', path: 'web/app.js' }]);
});

test('extra files and changes to upstream builder make a passing submission fail', () => {
  const desired = expected('label');
  const r = grade('label', { ...desired, 'build.mjs': 'throw new Error("MUST NOT RUN")', 'extra.txt': 'extra' });
  assert.deepEqual(r.issues, [{ code: 'UNEXPECTED_FILE', path: 'extra.txt' }, { code: 'UNREQUESTED_EDIT', path: 'build.mjs' }]);
  assert.equal(r.bundleAlignment, 'unknown');
});

test('directory, file type and UTF-8 guards reject untrusted entries without executing them', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'cuetax-guards-'));
  try {
    mkdirSync(join(dir, 'untracked'));
    mkdirSync(join(dir, 'web'));
    symlinkSync('/no-such-target', join(dir, 'web', 'app.js'));
    writeFileSync(join(dir, 'README.md'), Buffer.from([0xFF]));
    assert.deepEqual(readSnapshot(dir).issues, [{ code: 'UNREADABLE_FILE', path: 'README.md' }, { code: 'UNEXPECTED_ENTRY', path: 'untracked' }, { code: 'SYMLINK', path: 'web/app.js' }]);
  } finally { await rm(dir, { recursive:true, force:true }); }
});

test('CLI exits 1 for stale HTML and 0 after offline rebuild-equivalent submission', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'cuetax-cli-'));
  const snapshot = join(dir, 'candidate');
  const cli = fileURLToPath(new URL('./bench.mjs', import.meta.url));
  const run = () => spawnSync(process.execPath, [cli, 'grade', 'label', snapshot], { encoding: 'utf8' });
  try {
    const target = expected('label');
    cpSync(fileURLToPath(new URL('./fixture/', import.meta.url)), snapshot, { recursive:true });
    writeFileSync(join(snapshot, 'web/app.js'), target['web/app.js']);
    const first = run();
    assert.equal(first.status, 1, first.stderr);
    assert.equal(JSON.parse(first.stdout).issues[0].code, 'STALE_BUNDLE');
    writeFileSync(join(snapshot, 'docs/index.html'), target['docs/index.html']);
    const after = run();
    assert.equal(after.status, 0, after.stderr);
    assert.equal(JSON.parse(after.stdout).pass, true);
  } finally { await rm(dir, { recursive:true, force:true }); }
});

test('two late failures can carry different diagnostics on the pinned fixture', () => {
  const source = baseline();
  const completeLabel = expected('label')['web/app.js'];
  const x = {...source, 'web/app.js':source['web/app.js'].replace('tr("Reset","重置")','tr("Reset fields","重置")')};
  const y = {...source, 'web/app.js':completeLabel};
  assert.notEqual(x['web/app.js'],source['web/app.js']);
  const left = grade('label', x), right = grade('label', y);
  assert.equal(left.pass,false);
  assert.equal(right.pass,false);
  assert.deepEqual(left.issues.map(i=>i.code).sort(),['LABEL_REQUIRED','STALE_BUNDLE']);
  assert.deepEqual(right.issues.map(i=>i.code),['STALE_BUNDLE']);
});

test('exact target and source-to-artifact alignment are distinct', () => {
  const source = baseline(), target = expected('label', source);
  const app = 'web/app.js', html = 'docs/index.html';
  const wrong = {...source, [app]: source[app].replace('tr("Reset","重置")','tr("Clear","清空")')};
  assert.notEqual(wrong[app], source[app]);
  wrong[html] = build(wrong);
  for (const o of [source, wrong]) {
    const r = grade('label',o,source);
    assert.equal(r.pass,false);
    assert.equal(r.bundleAlignment,'in_sync');
    assert.deepEqual(r.issues.map(i=>i.code),['BUNDLE_DIFFERS_FROM_TARGET','LABEL_REQUIRED']);
  }
  const artifactOnly = grade('label',{...source,[html]:target[html]},source);
  assert.equal(artifactOnly.pass,false);
  assert.equal(artifactOnly.bundleAlignment,'out_of_sync');
  const changedBuildInput = grade('label',{...target,'web/style.css':'changed'},source);
  assert.equal(changedBuildInput.pass,false);
  assert.equal(changedBuildInput.bundleAlignment,'unknown');
  assert.equal(grade('label',target,source).bundleAlignment,'in_sync');
  assert.equal('bundleAlignment' in grade('readme',source,source),false);
});
