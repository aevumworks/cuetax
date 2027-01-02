# Fresh compiler acceptance per local project

A passing test runner is not itself proof that each project was
type checked. [Vitest #12466](https://github.com/vitest-dev/vitest/issues/12466)
reports cross-project incremental compiler state. The reporter
has a candidate fix. This read-only acceptance tool is independent
of that upstream patch.

Actual TypeScript 5.9.3 and Vitest 5.1.1, using the exact public
synthetic reproduction at
[45270f7](https://github.com/maschwenk/vitest-shared-build-info/tree/45270f748fec9ff758363a45e169c913b86ad14c),
show a project with a genuine compiler diagnostic which is not
reflected in its subsequent runner result. A separately created
nonincremental in-memory TypeScript program reports TS2322 for
that project and zero errors for the clean project, as expected.
No production project or external service is tested.

Use trusted local TypeScript installations and projects.
Create an explicit JSON roster of project IDs, config paths
(relative to the manifest or absolute), and the runner's Boolean
status:

```json
[
  {"id":"web","config":"web/tsconfig.json","runner_passed":true},
  {"id":"worker","config":"worker/tsconfig.json","runner_passed":true}
]
```

```sh
node isolated_typecheck_receipt.mjs node_modules/typescript/lib/typescript.js projects.json
```

Each project receives a fresh TypeScript program. No emit,
incremental builder, package installation or existing cache
is requested by the receipt. It returns error codes/counts and
runner agreement without diagnostic source text.
Exit 0 every project passes and agrees, 1 type errors or mismatch,
2 configuration/unavailable/unsupported. Composite projects or
project references are deliberately rejected rather than silently
changing their build semantics. This is a narrow local
compiler acceptance check, not a full test runner replacement.

[Native evidence](isolated-typecheck-observed.json). The native
replay uses a disposable copy of the pinned public fixture only;
the file bytes are unchanged during the fresh compiler audit.

Four additional local compiler controls verify a valid ordinary
program, a deliberate type mismatch, an unsupported composite
configuration, and an incomplete configuration. Neither ordinary
incremental setting emits a build-info file during acceptance.
