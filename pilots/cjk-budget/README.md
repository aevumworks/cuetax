# Long multilingual text: stable heuristic budget

[Gemini CLI #31097](https://github.com/google-gemini/gemini-cli/issues/31097)
reports an estimator discontinuity beyond 100,000 UTF-16 code units.
The actual pinned synchronous estimator (65067659) is replayed in Node 24,
without model calls, authentication or dependency installation.

| Input | Single original part | Same text split into small parts | Independent weighted estimate |
|---|---:|---:|---:|
| 100,001 ASCII units | 25,000 | 25,000 | 25,000 |
| 100,000 Chinese characters | 150,000 | 150,000 | 150,000 |
| 100,001 Chinese characters | 25,000 | 150,001 | 150,001 |
| 100,004 mixed units | 25,001 | 56,252 | 56,252 |
| 100,002 emoji UTF-16 units | 25,000 | 150,003 | 150,003 |
| 200,000 Chinese characters | 50,000 | 300,000 | 300,000 |

The [seven-case replay](observed.json) also tests 99,999 Chinese characters.
Removing the pinned long-text shortcut locally restores the original
short-text weighting for these cases and makes single/split inputs agree.
This is a candidate isolated calculation, not a benchmarked production
patch or exact model token counter. Actual function responses have a
separate estimation policy that this experiment does not change.

For a large text file, the standard-library checker incrementally decodes
strict UTF-8 and counts UTF-16 code units, using a fixed one-quarter token
per ASCII unit and one-and-a-half per non-ASCII unit. It floors once after
the full sum, regardless of byte partition; no content is printed. A
required original source SHA-256 and explicit estimated-token limit bind
the local check. It refuses malformed UTF-8, oversized input, and wrong pins.

```sh
python -S -B pilots/cjk-budget/text_budget.py input.txt --require-source-sha256 PIN --limit 150000
```

Exit 0 = within this declared heuristic limit, 1 = above it, 2 = invalid
evidence. The weighting intentionally mirrors the pinned default text
heuristic, not provider tokenization, context overhead, media, tools, or
actual billing.

```sh
curl -fsSL https://raw.githubusercontent.com/google-gemini/gemini-cli/65067659da4db7a7f354379b7aa118b3cf2b749a/packages/core/src/utils/tokenCalculation.ts -o tokenCalculation.ts
node pilots/cjk-budget/replay.mjs tokenCalculation.ts python
python -S -B -m unittest discover -s pilots/cjk-budget -v
```
