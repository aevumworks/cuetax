# Atomic configuration writes: path-identity receipt

[Gemini CLI #31086](https://github.com/google-gemini/gemini-cli/issues/31086)
reports a symlink lost during settings saving. The reporter already proposed a
fix; this is an independent local acceptance study, not an upstream PR.

We extracted the exact standalone `writeAtomicSync` function, including the
counter, from [pinned public source](https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/packages/cli/src/utils/commentJson.ts)
(SHA-256 `dd69be740e6416e32f3857afb5876f78d6a0fa2b8698384eb63aad1f63bc4574`).
With Node 24.24 on Linux, explicitly selected umask 022, and eight invented
files, the writer returned successfully and every selected entry contained the
new bytes. However, relative, absolute and chained symlinks lost their entry
type and their original target retained old bytes; a hardlink alias split
from its target; a dangling symlink was replaced; and a 0600 regular file
became 0644. A plain file and a symlinked parent directory preserved the
expected target. The mode observation is for this specific writer/umask,
not a claim about real credentials or all atomic writers.

[Observed data](observed.json) is from the isolated writer, not the complete
CLI lifecycle. The actual implementation is read from a checked hash; no
authentication, real settings, or model calls.

## Read-only preflight and postflight

Use explicit, non-secret, settled test files under one root. Enumerate every
alias whose relationship must persist. Capture before the write and again
after it; keep the before receipt and intended post-write SHA-256 separately.

```sh
node pilots/path-mutation/receipt.mjs capture ./fixture settings.json target.json > before.json
# Independently perform your approved write.
node pilots/path-mutation/receipt.mjs capture ./fixture settings.json target.json > after.json
node pilots/path-mutation/receipt.mjs review before.json after.json expected.json
```

`expected.json` is an object mapping approved relative paths to their intended
post-write SHA-256; all omitted files must retain their old digest. Both
snapshots must have the same explicit roster/platform. The receipt checks
leaf type, symlink text hash, canonical root-relative target, permissions on
POSIX (not ACLs), and alias partition among the supplied paths, independently
of content hashes. It does not require identical inode numbers after an atomic
replacement. It rejects missing/dangling or root-escaping files instead of
following them. Exit 0 matched, 1 changed, 2 invalid.

This is not a race-safe filesystem sandbox: use a settled, trusted test tree
with no concurrent path changes. Parent-link metadata itself, unlisted aliases,
ACLs, extended attributes, and authorization are outside scope. No file
contents are printed; avoid secret inputs even though the receipt prints hashes.

```sh
node --test pilots/path-mutation/receipt.test.mjs
node pilots/path-mutation/replay.mjs /path/to/pinned/commentJson.ts
```
