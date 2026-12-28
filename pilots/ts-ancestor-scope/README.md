# TypeScript source closure can escape the project

[OpenAI Node #3367](https://github.com/openai/openai-node/issues/3367)
reports ancestor-directory type imports. This independently tests the
published OpenAI 7.82.1 and TypeScript 6.0.3 packages (exact npm lock)
in a disposable nested project. No requests to the API are made.
The fictional source passes an invented `fetchOptions.unrelated` field.

| Declaration location | Compiler exit | Outside listed files |
| --- | ---: | ---: |
| none | 2 (TS2353) | 0 |
| inside project | 0 | 0 |
| ancestor only | 0 | 1 |
| inside and ancestor | 0 | 1 |
| ancestor with different field | 2 (TS2353) | 1 |

The source and SDK package bytes remain the same. A passing type check
does not establish that the approved project source closure was used;
a failed check may also read an outside declaration. The SDK's
deep relative probes are deliberate compatibility behavior; this study
does not propose an upstream patch or claim every ancestor is unwanted.
The appropriate project/workspace root and approved inputs are selected
independently. [Native results](observed.json).

## Gate a trusted compiler's explicit source-file list

Collect the actual TypeScript `--listFilesOnly` output separately from
compiler diagnostics; the receipt does not invoke or modify the compiler.
Use a settled, trusted project tree and absolute paths. Compiler invocation
itself may read ambient declarations before this check.

```sh
node node_modules/typescript/bin/tsc -p . --listFilesOnly > sources.txt
node pilots/ts-ancestor-scope/receipt.mjs capture ./approved-root sources.txt > observed.json
node pilots/ts-ancestor-scope/receipt.mjs review approved.json observed.json APPROVED_SHA256
```

The approved snapshot is retained independently from a known intended
environment; it must have no outside files relative to the chosen root.
Inputs are bounded. Paths and canonical in-root destinations with file
bytes SHA-256 and sizes are checked. External lexical paths or links
resolving outside are counted but not read by this receipt or printed.
Exit 0 match/admitted capture, 1 mismatch/outside scope, 2 unavailable.
This is not a sandbox, a type checker, a proof of compiler output,
a complete build bill of materials or validation of tsconfig flags,
compiler version, environment or npm lock. The normal type check remains
separate.

```sh
npm ci --ignore-scripts --omit=optional --prefix pilots/ts-ancestor-scope
node pilots/ts-ancestor-scope/replay.mjs
node --test pilots/ts-ancestor-scope/receipt.test.mjs
```
