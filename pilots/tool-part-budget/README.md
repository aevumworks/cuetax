# A text budget can depend on its message envelope

The existing [long multilingual text pilot](../cjk-budget/README.md)
examines the 100,000 UTF-16 unit shortcut in Gemini CLI's default text
heuristic. This distinct experiment runs the exact pinned synchronous
estimator (65067659, source SHA in observed JSON) with fictional tool
responses and nested parts. No API or model tokenizer is called.

| Same 6,000 UTF-16 units / envelope | Actual pinned heuristic | Declared weighted policy |
|---|---:|---:|
| ASCII text | 1,500 | 1,500 |
| ASCII tool string (4-unit name) | 1,501 | 1,501 |
| Chinese plain text | 9,000 | 9,000 |
| Chinese tool string | 1,501 | 9,001 |
| Chinese tool object | 1,504 | 9,004 |
| Emoji tool string | 1,501 | 9,001 |
| Nested Chinese text within depth cap | 9,001 | 9,001 |
| Chinese text past nested depth cap | 4 | unavailable |

The upstream source deliberately uses different policies for tool
payloads and limits recursion. This is an independently declared local
policy, not an assertion of API token counts, a product bug report,
a conservative bound on actual bills, or a production patch.

## Pinned local estimate before handing context to a model

```sh
node pilots/tool-part-budget/receipt.mjs parts.json APPROVED_SHA256 9000
```

The bounded input is a UTF-8 JSON array of exact plain `{"text":"..."}`
parts and `{"functionResponse":{"name":"tool","response":"..."}}`
parts, optionally with nested `parts`. Object payloads are serialized
using the current JS runtime's JSON.stringify. Use own serialized
trusted inputs; this does not check duplicate JSON keys, numeric
lexemes, arbitrary SDK part fields, media, prompt overhead or model
tokenization. Unsupported fields and depth above three refuse instead
of returning a misleading zero. Strict input SHA-256, unit and part
budget apply. One-quarter ASCII and 1.5 non-ASCII per UTF-16 unit,
floor once, text/tool attributed separately. No content printed.
Exit 0 within policy, 1 above limit, 2 unavailable.

[Recorded eight-scenario results](observed.json).

```sh
node --test pilots/tool-part-budget/receipt.test.mjs
node pilots/tool-part-budget/replay.mjs pinned-tokenCalculation.ts
```
