# Retained tool output: session identity is not enough

[Gemini CLI #31092](https://github.com/google-gemini/gemini-cli/issues/31092)
reports that chat compression may overwrite the full-output attachment that
older context still references. The reporter already has a proposed patch.

The independent CPU-only replay isolates the exact two writer functions from
pinned upstream source and checks the call site (commit 65067659); it executes
no model, CLI account or full compression service. Three fictional outputs,
each 170,000 bytes, arrive from session A, session B, and resumed session A.

| Trial | Distinct paths | Older reference rejections |
|---|---:|---:|
| Counter restarts, no session | 1 | 2 |
| Session partition only | 2 | 1 |
| Session + distinct generation identifier | 3 | 0 |

This is an actual writer replay, not a production patch: generation identity
is assumed unique in the fixture, not guaranteed by any upstream allocator.
The [recorded results](observed.json) contain no tool output text.

```sh
curl -fsSL https://raw.githubusercontent.com/google-gemini/gemini-cli/65067659/packages/core/src/utils/fileUtils.ts -o fileUtils.ts
curl -fsSL https://raw.githubusercontent.com/google-gemini/gemini-cli/65067659/packages/core/src/context/chatCompressionService.ts -o chatCompressionService.ts
node pilots/tool-output-retention/replay.mjs fileUtils.ts chatCompressionService.ts python
```

For real local settled artifacts, retain an independently approved manifest
of `{"schema":"cuetax.tool-output-retention.v1","outputs":[{"session":"A","generation":0,"call":"c1","bytes":3,"sha256":"..."}]}`.
The observed manifest uses the same identity fields but replaces bytes/hash
with `"path":"tool-outputs/session-A/example.txt"`.
The path is relative to a caller-selected root and is never taken as a
shell command. No output content or filename is printed in the report;
the rejected ordinal refers to the approved manifest order.

```sh
python -S -B pilots/tool-output-retention/review.py ROOT approved.json observed.json --require-approved-sha256 PIN
```

Exit 0 = exact retained bytes for all declared owners, 1 = missing,
changed, unavailable or extra reference, 2 = invalid manifest/approval.
The verifier rejects linked/reparse paths and detects ordinary file changes
during reading; run on a settled directory you control, not an adversary
mutating the filesystem concurrently. It does not establish truth of a
manifest copied from the producer after corruption, does not inspect hidden
model context, and does not infer an upstream fix. Exact shared content
is allowed, since this checks current delivery rather than future liveness.
