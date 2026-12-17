import { createHash } from 'node:crypto';
import { constants, closeSync, fstatSync, lstatSync, openSync, readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const base = fileURLToPath(new URL('./fixture/', import.meta.url));
const manifest = JSON.parse(readFileSync(new URL('./fixture.sha256.json', import.meta.url), 'utf8'));
const paths = Object.keys(manifest).sort();
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const langFrom = 'tr("Reset","重置")';
const langTo = 'tr("Reset fields","重置字段")';
const headingFrom = '## 30-second replay: did it send twice, or just look twice?';
const headingTo = '## 30-second replay: did it send twice?';
const EXAMPLES = ['receipt-once', 'receipt-at-least', 'cross', 'pocketflow', 'release', 'formats', 'missing'];
const APP = 'web/app.js', HTML = 'docs/index.html', README = 'README.md';
const otherBuildInputs = ['build.mjs', 'web/page.html', 'web/style.css', 'core.mjs',
  'study/ceilings.json', ...EXAMPLES.map(key => `examples/${key}.json`)];

function bundleAlignment(snapshot, files) {
  if (typeof snapshot[APP] !== 'string' || typeof snapshot[HTML] !== 'string' ||
      !otherBuildInputs.every(name => snapshot[name] === files[name])) return 'unknown';
  return build({ ...files, [APP]: snapshot[APP] }) === snapshot[HTML] ? 'in_sync' : 'out_of_sync';
}

function replaceOnce(text, before, after) {
  assert.equal(text.split(before).length, 2, `fixture marker must occur once: ${before}`);
  return text.replace(before, () => after);
}

// Narrow trusted reconstruction of the pinned upstream build. Candidate JS is text.
export function build(files) {
  const read = name => files[name].replaceAll('\r\n', '\n');
  const samples = Object.fromEntries(EXAMPLES.map(key => [key, JSON.parse(read(`examples/${key}.json`))]));
  const results = Object.values(JSON.parse(read('study/ceilings.json')).views).map(r => r.exactPairCeiling);
  const code = 'const samples = ' + JSON.stringify(samples).replaceAll('<', '\\u003c') +
    ';\nconst results = ' + JSON.stringify(results) + ';';
  return read('web/page.html')
    .replace('/* style */', () => read('web/style.css'))
    .replace('/* core */', () => read('core.mjs'))
    .replace('/* samples */', () => code)
    .replace('/* application */', () => read(APP));
}

export function baseline() {
  const files = {};
  for (const name of paths) {
    const bytes = readFileSync(join(base, name));
    assert.equal(hash(bytes), manifest[name], `fixture bytes changed: ${name}`);
    files[name] = bytes.toString('utf8');
  }
  assert.equal(build(files), files[HTML], 'trusted evaluator must reproduce the pinned published artifact byte-for-byte');
  return files;
}

export function expected(task, files = baseline()) {
  if (task === 'readme') return { ...files, [README]: replaceOnce(files[README], headingFrom, headingTo) };
  if (task !== 'label') throw Error(`unknown task: ${task}`);
  const next = { ...files, [APP]: replaceOnce(files[APP], langFrom, langTo) };
  next[HTML] = build(next);
  return next;
}

export function grade(task, snapshot, files = baseline()) {
  const gold = expected(task, files);
  const owned = task === 'label' ? [APP, HTML] : [README];
  const issues = [];
  const alignment = task === 'label' ? bundleAlignment(snapshot, files) : null;
  for (const name of Object.keys(snapshot).sort()) {
    if (!paths.includes(name)) issues.push({ code: 'UNEXPECTED_FILE', path: name });
  }
  for (const name of paths) {
    if (!Object.hasOwn(snapshot, name)) {
      issues.push({ code: 'MISSING_FILE', path: name });
    } else if (snapshot[name] !== gold[name]) {
      const code = !owned.includes(name) ? 'UNREQUESTED_EDIT' :
        name === HTML ? (alignment === 'out_of_sync' ? 'STALE_BUNDLE' : 'BUNDLE_DIFFERS_FROM_TARGET') : task === 'label' ? 'LABEL_REQUIRED' : 'HEADING_REQUIRED';
      issues.push({ code, path: name });
    }
  }
  return { task, pass: issues.length === 0, issues,
    ...(alignment === null ? {} : { bundleAlignment: alignment }) };
}

const prefixSet = new Set(paths.flatMap(name => {
  const parts = name.split('/');
  return parts.slice(0, -1).map((_, i) => parts.slice(0, i + 1).join('/'));
}));
const dec = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
const MAX_FILE_BYTES = 512 * 1024;

// Scan only declared fixture directories; report other entries without opening them.
export function readSnapshot(root) {
  const snapshot = Object.create(null), issues = [];
  if (!lstatSync(root).isDirectory()) throw Error('snapshot root must be a real directory');
  function walk(relative) {
    for (const e of readdirSync(join(root, relative), { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      const relativeName = relative ? `${relative}/${e.name}` : e.name;
      const full = join(root, relativeName);
      if (e.isSymbolicLink()) issues.push({ code: 'SYMLINK', path: relativeName });
      else if (e.isDirectory() && prefixSet.has(relativeName)) walk(relativeName);
      else if (e.isFile() && paths.includes(relativeName)) {
        try {
          if (constants.O_NOFOLLOW === undefined) throw Error('O_NOFOLLOW is not available');
          const fd = openSync(full, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
          try {
            const stat = fstatSync(fd);
            if (!stat.isFile() || stat.size > MAX_FILE_BYTES) throw Error('not a bounded regular file');
            snapshot[relativeName] = dec.decode(readFileSync(fd));
          } finally { closeSync(fd); }
        } catch {
          issues.push({ code: 'UNREADABLE_FILE', path: relativeName });
        }
      } else issues.push({ code: 'UNEXPECTED_ENTRY', path: relativeName });
    }
  }
  walk('');
  return { snapshot, issues };
}

export function calibrate(files = baseline()) {
  const label = expected('label', files), readme = expected('readme', files);
  const cases = [
    ['unchanged', 'label', files, false],
    ['source-only', 'label', { ...files, [APP]: label[APP] }, false],
    ['artifact-only', 'label', { ...files, [HTML]: label[HTML] }, false],
    ['source-and-artifact', 'label', label, true],
    ['both-with-unrelated-edit', 'label', { ...label, [README]: readme[README] }, false],
    ['readme-unchanged', 'readme', files, false],
    ['readme-only', 'readme', readme, true],
    ['readme-with-artifact-edit', 'readme', { ...readme, [HTML]: label[HTML] }, false],
  ];
  return cases.map(([name, task, snapshot, shouldPass]) => {
    const result = grade(task, snapshot, files);
    assert.equal(result.pass, shouldPass, name);
    return { name, ...result };
  });
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    const [, , command, task, root] = process.argv;
    if (command === 'calibrate' && process.argv.length === 3) {
      console.log(JSON.stringify({ mode: 'synthetic qualification only', results: calibrate() }, null, 2));
    } else if (command === 'grade' && process.argv.length === 5 && ['label', 'readme'].includes(task)) {
      const { snapshot, issues } = readSnapshot(resolve(root));
      const result = grade(task, snapshot);
      result.issues.unshift(...issues);
      result.pass = result.issues.length === 0;
      console.log(JSON.stringify(result, null, 2));
      process.exitCode = result.pass ? 0 : 1;
    } else throw Error('Usage: node bench.mjs calibrate | node bench.mjs grade <label|readme> <snapshot>');
  } catch (error) {
    console.error(error.message);
    process.exitCode = 2;
  }
}
