# Exact repeat detection is not a coverage or call budget

[Linger #1647](https://github.com/simplexai-labs/linger/issues/1647) describes
a long one-character-at-a-time scan whose arguments change every iteration.
The reporter has a genuine upstream reproduction. This independent pilot
does not claim to replay the Linger guard or estimate its latency/cost.

Actual Python reads of one invented 256-byte file demonstrate a complementary
policy for a known, finite **byte-range** task: independently approve which
bytes must be covered and cap read-call count and consecutive no-progress
calls. Check each observed range against the approved source digest and
actual bytes, and count unique coverage rather than cumulative bytes or
string equality. An overlapping useful page is permitted.

| Actual local read pattern | Calls | Covered distinct bytes | Verdict |
|---|---:|---:|---|
| Whole range | 1 | 256 | match |
| 64-byte pages | 4 | 256 | match |
| One byte per call | 256 | 256 | differs (first exceeds call cap at 9) |
| Repeated page then rest | 7 | 256 | differs (third zero-gain at call 4) |
| Overlapping useful reads | 3 | 256 | match |
| Partial scan | 2 | 128 | differs |
| Wrong range digest / incomplete trace | 1 each | 0 / 256 | unverified |

```sh
python -S -B pilots/read-progress/replay.py
python -S -B pilots/read-progress/receipt.py contract.json source.bin observed.json --require-contract-sha256 APPROVED_SHA256
```

Contract: `{"source_sha256":"HEX","start":0,"end":256,"max_calls":8,"max_zero_gain_streak":2}`.
Observed: `{"trace_complete":true,"reads":[{"offset":0,"length":64,"sha256":"HEX"}]}`.
Bounds: source ≤16 MiB, trace ≤16 MiB, summed range work ≤64 MiB.
Exit 0 pass, 1 known mismatch, 2 unavailable. The receipt never emits
source bytes, invokes a command or stops a live agent. Only a complete,
independently gathered trace can support a verdict. This is not suitable
for arbitrary shell-command interpretation, live mutable files, semantic
reading quality, general pagination or token/billing estimates. A separately
designed execution guard would need to apply the rule before admitting
more calls.

## Actual native repeat-tracker control

A second experiment executes the pinned repeat tracker from current public
Linger source d4a41984ce984932e767746e417cb43b219ecc14, SHA-256
`19fe7282acc4bd04b4f6314a3e168c28b472ce1da720c51b92e5fcfbd47fdecb`.
The exact class and repeat helper slice are isolated in Node24; only
fictional successful non-shell read events and actual tiny file reads are
supplied. This is *not* Pi RPC or a general shell/UI guard.

| Sequence | Actual tracker admitted | Blocked | Warnings | Independent coverage/budget |
|---|---:|---:|---:|---|
| Whole | 1 | 0 | 0 | pass |
| 64-byte pages | 4 | 0 | 0 | pass |
| One byte at a time | 256 | 0 | 0 | differs, first call-budget violation 9 |
| Same page requested 25 times | 5 | 20 | 1 | differs, only 64/256 covered |
| Useful overlap | 3 | 0 | 0 | pass |

The existing tracker protects against identical repetitions, while a
separately approved finite-range budget catches micro-progress. Neither
can infer a general task's semantic progress. The independent receipt
assesses after observation; it does not override or bypass any upstream
guard, proactively stop tool use, or imply an upstream fix.

```sh
node pilots/read-progress/linger-guard-replay.mjs pinned-pi-mcp.mjs
```
