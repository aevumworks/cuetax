# TypeScript declaration origin: same source, different acceptance

[OpenAI Node issue #3367](https://github.com/openai/openai-node/issues/3367)
reports that the SDK's relative ancestor declaration imports can alter
the types accepted by an unchanged consumer. We independently checked
the published openai 7.82.1 package and TypeScript 6.0.3. Registry archive
SHA-256:

- openai: `f8a5e81ce40c3135928ffe20afd7a54a95a7ca5c871e0b0f1e5cd7738f01b754`
- typescript: `33cd0ee1beaa8c9e9d15a9da836c62ddea4c34a42d7c2d349dbc80d94165d22a`

Both archives were checked against their registry SHA-512 integrities
before extraction. No SDK module is executed. TypeScript's native
compiler API runs 16 isolated program compilations using the same
application source, with CommonJS and ESM entry points, strict mode and
skipLibCheck. Synthetic peer package declarations contain two distinct
properties, and the compiler's loaded source files are observed directly.

| Peer declaration placement | Released SDK accepts ancestor/local properties | Bare-import control accepts ancestor/local properties |
| --- | --- | --- |
| Neither | no/no | no/no |
| Ancestor only | yes/no | yes/no |
| Local only | no/yes | no/yes |
| Both | yes/yes | no/yes |

Both module modes agree. The unchanged SDK loads both versions when
both are available; replacing just the UndiciTypesRequestInit alias
with a bare import in disposable copies of both declaration files
limits that alias to the nearest package, but **does not prevent
ancestor resolution when no local package is present**. This control
is not an upstream patch; changes to optional peer-import resolution
require a wider compatibility review. A valid dispatcher option is
accepted in every scenario. The original and control never contact an
API or issue a request.

To replay, download the two named npm archives, verify the hashes,
extract them separately and run:

```sh
node pilots/typescript-origin/replay.cjs /path/to/openai/package /path/to/typescript/package
```

[Actual compiler observations](observed.json). Record actual loaded
declaration origins instead of inferring compilation inputs only from
the project lockfile or final exit code. This is a bounded experiment
with fictional peer packages, not a claim about all TS resolver modes,
nor an independent newly submitted bug.

## Audit a selected project before trusting a green type check

```sh
node pilots/typescript-origin/source-origin.cjs /path/to/trusted/typescript/package /path/to/project/tsconfig.json
```

This invokes the specified trusted TypeScript compiler on the selected
configuration with noEmit, then records the actual loaded program
sources and diagnostics. Project files are admitted only when their
**physical** path is within the configuration's directory. Recognized
compiler default library files within the selected compiler package's
lib directory are reported separately. The receipt includes per-source
relative path and SHA-256 of decoded compiler source text (not raw file
bytes), count of unqualified external sources/declarations and diagnostic
codes. It never emits external paths or source text. Exit 0 requires
both no external sources and no diagnostics, exit 1 means rejected,
exit 2 means unavailable. Project references are explicitly unsupported.

This is not a sandbox or a complete configuration/lockfile dependency
capture: TypeScript can resolve/read external files before the tool
reports their presence. Use only a trusted compiler and projects you
are allowed to read. Monorepos, legitimate external peers, symlinked
package stores and alternate compiler layouts may require broader
explicit policy; this intentionally narrow policy does not silently
admit them. It never modifies the project or executes the SDK.

```sh
node pilots/typescript-origin/source-origin-replay.cjs /path/to/openai/package /path/to/typescript/package
```

Seven actual CLI controls include a green type-check importing an
external declaration, same code after removal, locally owned peer,
physical symlink/junction escape and missing config. The only output
normalization for the link case is presence/absence of an external
declaration: OS/resolver alias count is permitted to differ. The original 16-case replay identifies the actual loaded fictional peer
declarations using their distinct exact source text, independent of
path spelling. This is fixture-specific origin evidence, not a general
physical-path proof. It replaces the path comparison that failed on
Windows while retaining every type-acceptance assertion. The separate
source-origin CLI continues to evaluate physical paths, including a
symlink/junction control.

An ES5-target default-library control also distinguishes `lib.d.ts`
from the `lib.*.d.ts` naming pattern. The earlier receipt refused
the actual compiler's own default `lib.d.ts` with zero TS diagnostics;
the corrected policy still requires both the physical compiler lib
root and TypeScript's default-library classification. The current
eight CLI controls cover this case. External default-library and
external-within-compiler-lib counts are separately reported, so a
rejected clean project can be diagnosed without disclosing paths.
The subsequent same-volume, verified-materialization fixture qualified both platforms.

Windows CI's fixture reported 209 SDK declaration sources outside the
temporary project even though the type check was green. The physical
origin gate rightly refused them. The replay now creates a disposable
same-volume project, explicitly materializes ordinary SDK files and
checks every copied file's bytes and physical containment before
compilation. It adds diagnostics distinguishing the original SDK
package, logical fixture path and physical fixture path. No external SDK path is silently allowlisted. Both native replay steps passed on Linux and Windows: https://github.com/aevumworks/cuetax/actions/runs/52212659441


## Compare two qualified source receipts

```sh
python -S -B pilots/typescript-origin/compare_source_receipt.py approved.json received.json --require-approved-sha256 HEX
```

Capture both receipts separately with the source-origin CLI and pin the
approved receipt bytes independently. The comparator requires exact
compiler version, admitted (origin, relative path, decoded text SHA-256,
declaration flag) inventory, and a qualified observed result. It reports
missing/changed approved source ordinals and unexpected counts, not file
contents. Source row order is immaterial. It refuses duplicate identity,
unsupported paths, contradictory counts and wrong approval pins.

Two actual native TypeScript compilations both accept the same application
source and have identical file counts. Changing only an included
declaration from `type Peer = string` to `type Peer = "x"` changes the
receipt, with exactly one differing source. This comparison does not
establish configuration, package metadata, compiler executable hash or
full build reproducibility; it verifies only the explicit captured scope.

```sh
node pilots/typescript-origin/compare-replay.cjs /path/to/typescript/package python
```

Eight native CLI controls, plus 10,000 independently generated file
records exercising exact comparison and selected digest/path drift.
