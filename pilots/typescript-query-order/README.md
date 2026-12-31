# TypeScript query-order observation receipt

A coding assistant can ask its compiler for a callback's return type before
or after other queries. When the same source and version produce different
displayed types, a cached type observation is not independent evidence.

[TypeScript #66123](https://github.com/microsoft/TypeScript/issues/66123)
reports this on 7.2.0-dev.20261217.1. Our independent ordinary synthetic
experiment used five callbacks, three schedules (cold return query,
contextual-type query first, semantic diagnostics first) and two isolated
repeats: 30 actual native snapshots. All observations were exactly
repeatable across the two runs. Three exhaustive-switch cases had a
different displayed return type under different schedules; an intentionally
partial switch and a direct-return control were invariant. Semantic
diagnostics alone did not make the three exhaustive cases agree with
the contextual-type-first query.

The receipt is deliberately about **displayed type observation consistency**,
not semantic equivalence of arbitrary TypeScript types. The type string
can differ in representation even when semantics agree. A source hash
and compiler version are retained for each observation. Missing schedules
are differences; duplicate rows or mismatched source/version are
unavailable. It does not prove that the observer honestly executed the
specified schedule; the native replay builds fresh snapshots explicitly.

## Run the captured receiver without any dependencies

```sh
node pilots/typescript-query-order/cli-replay.mjs
```

Six actual file-based CLI controls check native report disagreement,
a consistent synthetic control, missing schedule, duplicate, wrong
approval pin and wrong compiler version. Input files remain unchanged.
For your own captured rows:

```sh
node pilots/typescript-query-order/review.mjs approved.json observations.json APPROVED_SHA256
```

The approval schema is the `plan` in observed.json; provide one
explicit row for each approved case/schedule. Exit 0 = invariant,
1 = different/missing, 2 = unavailable. No compiler or candidate
code runs in the receiver.

## Native replay

Use Node 24, install the exact prerelease compiler and platform package
from the lockfile, with lifecycle scripts disabled:

```sh
npm ci --ignore-scripts --include=optional --prefix pilots/typescript-query-order
node pilots/typescript-query-order/replay.mjs
```

The experiment reads only synthetic in-memory TypeScript snippets
and disposes each snapshot and compiler connection. This is a narrow
reproduction, not an upstream patch or a claim about all compiler versions.
