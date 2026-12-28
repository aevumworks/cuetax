# Identical output, different loop-detector decisions

Gemini CLI [#31091](https://github.com/google-gemini/gemini-cli/issues/31091)
has a proposed two-regex correction for divider and bullet detection.
This independent study examines a separate chunk-boundary condition.
The exact pinned content-tracking methods and constants from
[65067659](https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/packages/core/src/services/loopDetectionService.ts)
are isolated in a fresh class (original SHA-256 recorded in the
observations); the model, telemetry, other service paths and tool
history are not run.

A fictional fenced body contains repeated lowercase text. Only its
delivery partition changes. The same complete text hash can have four
different observed states:

| Partition of complete fenced text | Repetition flagged | Final in-code state |
|---|---|---|
| one chunk | yes | false |
| complete opening/body/closing chunks | no | false |
| opening split across chunks | yes | true |
| closing split across chunks | no | true |

Adding identical repeated plain text after the fence is detected when
the closing delimiter is intact, but not when it was split.
The two ordinary plain-text partitions both detect repetition. Applying
only the reported regex correction locally leaves all eight observed
results identical, so it does not address this boundary. These are
synthetic content-method results; not a full service reproduction,
new upstream submission, or claim that all production streams behave
this way.

[Observed 8 partitions and 3 receipt groups](observed.json).

## Independent partition test gate

Prepare a pinned contract for the *complete* UTF-8 text and an explicitly
approved outcome, e.g.
`{"text_sha256":"APPROVED_TEXT_HASH","detected":false,"final_in_code":false}`.
Record two or more genuinely distinct observed chunk arrays:
`{"name":"split A","chunks":["...","..."],"detected":false,"final_in_code":false}`.
Then:

```sh
node pilots/loop-chunk-boundary/receipt.mjs contract.json observations.json APPROVED_CONTRACT_SHA256
```

The checker reconstructs the full text, verifies its independently
pinned hash (including Unicode characters split across chunks), requires
distinct partition layouts and compares decisions/final state against
the declared outcome. Acceptance must not depend on any one convenient
partition. Exit 0 pass, 1 mismatch, 2 unavailable. No raw text printed.
It cannot establish whether a detector is semantically correct on its
own; the caller owns the expected decision and genuine observations.
Bounded synthetic test inputs only; no model calls.

```sh
node --test pilots/loop-chunk-boundary/receipt.test.mjs
node pilots/loop-chunk-boundary/replay.mjs pinned-loopDetectionService.ts
```
