import {createHash} from 'node:crypto';
import {lstat, open, realpath, readFile} from 'node:fs/promises';
import path from 'node:path';

const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const MAX = 16 * 1024 * 1024;
function key(identity) {
  if (!Array.isArray(identity) || identity.length !== 4 ||
      identity.some(v => typeof v !== 'string' || !v || v.length > 2048)) {
    throw new TypeError('Expected session, occurrence, tool, call identity');
  }
  return digest(JSON.stringify(identity)) + '.bin';
}
async function rootPath(root) {
  const info = await lstat(root);
  if (!info.isDirectory() || info.isSymbolicLink()) throw new Error('ordinary private root required');
  return realpath(root);
}

// The caller owns a private, quiet directory and retains the original receipt.
// Exclusive creation refuses reuse of an occurrence, even with identical bytes.
export async function capture(root, identity, payload) {
  if (!Buffer.isBuffer(payload) || payload.length > MAX) throw new TypeError('bounded byte payload required');
  const bytes = Buffer.from(payload);
  const leaf = key(identity);
  const id = [...identity];
  const dir = await rootPath(root);
  const f = await open(path.join(dir, leaf), 'wx', 0o600);
  try { await f.writeFile(bytes); } finally { await f.close(); }
  return {identity:id, leaf, bytes:bytes.length, sha256:digest(bytes)};
}

// Return observed bytes only after comparing them to independent evidence.
// This is not a sandbox against concurrent hostile modifications.
export async function retrieve(root, receipt, expectedIdentity) {
  const expectedLeaf = key(expectedIdentity);
  if (receipt?.leaf !== expectedLeaf || key(receipt.identity) !== expectedLeaf ||
      !Number.isSafeInteger(receipt.bytes) || receipt.bytes < 0 || receipt.bytes > MAX ||
      typeof receipt.sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(receipt.sha256)) {
    throw new Error('invalid or misbound reference');
  }
  const file = path.join(await rootPath(root), expectedLeaf);
  const info = await lstat(file);
  if (!info.isFile() || info.isSymbolicLink() || info.size !== receipt.bytes) throw new Error('invalid reference file');
  const bytes = await readFile(file);
  if (bytes.length !== receipt.bytes || digest(bytes) !== receipt.sha256) throw new Error('reference bytes changed');
  return bytes;
}
