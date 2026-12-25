# Static read-span pilot on Gemini CLI source

Google's public [AST-aware read/search investigation #22747](https://github.com/google-gemini/gemini-cli/issues/22747) motivates an inexpensive structural baseline before model-based task evaluations. This pilot tests retrieval boundaries, not agent quality.

At pinned [Gemini CLI commit 6506765](https://github.com/google-gemini/gemini-cli/tree/65067659da4db7a7f354379b7aa118b3cf2b749a/packages/core/src/tools), TypeScript 5.9.3 parsed all 39 tracked top-level non-test, non-declaration TypeScript files in the tools directory. Every named function declaration, method and getter/setter with a body and identifier name was counted, including nested declarations. The 424 exact AST spans include attached JSDoc, are independently parsed as standalone functions or wrapped class members, and total 455,971 UTF-8 bytes. This counts independent retrieval requests, not a deduplicated session.

A line-window baseline is given the correct identifier line (no search failures), then reads a symmetric clipped window around it. Completeness means containing the entire AST-declared span, not an inference about the code.

| Window centered on identifier | Complete / 424 | Total UTF-8 bytes across all 424 requests | Bytes for complete requests | AST bytes for those same complete requests |
| --- | ---: | ---: | ---: | ---: |
| ±10 lines | 182 | 250,216 | 96,925 | 34,686 |
| ±25 lines | 285 | 603,683 | 388,753 | 94,197 |
| ±50 lines | 353 | 1,183,816 | 966,461 | 177,052 |
| ±100 lines | 393 | 2,254,262 | 2,054,412 | 265,497 |
| Exact AST span | 424 | 455,971 | 455,971 | 455,971 |

The median span is 16 lines and the maximum is 708. At ±25 lines, the baseline still clips 139 targets despite reading more bytes overall than exact AST spans for all targets. Shorter windows may be enough when the whole declaration is not needed; long declarations can exceed practical budgets even with exact retrieval.

## Reproduce

Use a clean checkout of the pinned public commit and install the optional parser outside this repository, in a new scratch directory. No upstream source or dependency is redistributed.

```sh
git clone https://github.com/google-gemini/gemini-cli.git /tmp/gemini-ast-source
git -C /tmp/gemini-ast-source checkout --detach 65067659da4db7a7f354379b7aa118b3cf2b749a
mkdir /tmp/cuetax-ts-parser
npm --prefix /tmp/cuetax-ts-parser install --ignore-scripts --no-audit --no-fund typescript@5.9.3
NODE_PATH=/tmp/cuetax-ts-parser/node_modules node pilots/typescript-spans/study.cjs /tmp/gemini-ast-source
```

Limitations: AST boundary completeness is the selection criterion, so the AST arm is complete by construction. Re-parsing only detects local syntax errors, not type correctness. No actual agent was run, no model tokens measured, no import/type dependencies or cross-file context retrieved, and no claim is made about model score or tool latency. This optional public-source pilot is not part of default offline CI.
