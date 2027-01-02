# Portable strict-map handoff kit

A small offline application combines the [closed-object declaration check](CLOSED-OBJECT-RECEIPT.md)
and [reversible integer-map contract](CLOSED-INTEGER-MAP.md). It does not
change schemas automatically or contact any model or API.

Download [strict-map.pyz](strict-map-demo/strict-map.pyz),
[actual intercepted schema](strict-map-demo/schema.json),
[approved map](strict-map-demo/approved.json) and
[matching candidate](strict-map-demo/matching.json).
Python 3.10+ standard library only. Each operation requires an independent
SHA-256 pin of its approved input; the candidate in check is the untrusted
comparison input, not an approval source.

```sh
python -S strict-map.pyz inspect schema.json --sha256 SCHEMA_SHA
python -S strict-map.pyz encode approved.json --sha256 PLAN_SHA
python -S strict-map.pyz check approved.json matching.json --sha256 PLAN_SHA
```

The encoded representation uses decimal strings for exact integer
transport. Decode produces exact JSON integer tokens; a downstream binary64
JSON reader may round them, so use the decimal-entry format if that reader
cannot preserve integers. No API acceptance or semantic model correctness
claim is made.

Six actual detached CLI operations were checked: schema inspection,
encoding, decoding, matching map, changed value, duplicate key. The
[changed](strict-map-demo/changed.json) candidate returns exit 1 despite being
a valid map; [duplicate](strict-map-demo/duplicate.json) returns exit 2.
A wrong approved hash also returns 2. Output verdicts for comparison give
counts only, preserving data privacy. Deterministic rebuild checks the
portable application's bytes.

PLAN_SHA: `7432f7b83ea32acf171ee847cccf907b9a105df7fd867f5e51250186a36bccfd`.

SCHEMA_SHA: `c000a9a86955e10d4396bbd992bbbb29f59dc464d3d69645c3bf019edcf34a0f`.

Application SHA-256: `f1e8d283a3c995b27fc249b4f0af858ae1589aae7b9f2158dca4ed0a7423912a`.
