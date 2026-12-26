# Exact small-context selection under a declared token budget

A prompt budget and an instruction's usefulness are different quantities.
This optional offline pilot enumerates every subset of up to eight explicitly
named documents while retaining all required documents. Each candidate is
assembled in the supplied order with two LF separators and actually
tokenized. It chooses the greatest sum of **user-supplied** integer weights
among feasible candidates, breaking ties by smaller actual token count,
then path list. This is not an automatic judgment of instruction value.

Use the frozen public CueTax source
[70743f8](https://github.com/aevumworks/cuetax/tree/70743f889227755eb4992c715c7ac76626b79115)
to rerun the fixed six-document plan with a 4,000-token budget:

```sh
python -m pip install tiktoken==0.12.0
python pilots/inventory/token_selection.py /path/to/pinned-cuetax pilots/inventory/token-selection-plan.json
```

The six-file order, README requirement, fictional weights and budget were
fixed before counting. Two actual tiktoken runs with the same vocabularies
produced identical [observations](token-selection-observed.json).
Each encoding evaluated all 32 subsets and had 12 feasible candidates.

| Encoding | Required-only tokens | Exact optimum weight / tokens | Ordered greedy weight / tokens |
| --- | ---: | ---: | ---: |
| cl100k_base | 1,924 | 14 / 3,995 | 14 / 3,995 |
| o200k_base | 1,907 | 14 / 3,969 | 14 / 3,969 |

Both methods chose README, PILOT-PROTOCOL, TRACE and FEASIBILITY. **There
was no observed advantage of exhaustive selection on this plan.** The
synthetic unit control shows another explicitly weighted budget where
ordered greedy gets weight 5 and exact selection gets weight 8, and a
nonadditive counter control verifies that actual assembly size is used.

The plan accepts 1–8 unique Markdown paths, a required subset, one
integer weight in 0–1000 for each path, a budget in 0–100000, and 64 KiB
total input bytes. The report contains file digests and selected paths,
not instruction text. No document is changed or removed. Exit 0 means
a feasible selection exists in both explicitly named encodings, 1
means at least one encoding has no feasible set, and 2 indicates an invalid
or unavailable measurement. First use of tiktoken may download its public
vocabulary; no model endpoint or instruction content is sent. These
token counts exclude message framing, cache behavior and provider-specific
tokenizers. They do not establish actual agent quality or token billing;
use measured task ablation before removing instructions.
