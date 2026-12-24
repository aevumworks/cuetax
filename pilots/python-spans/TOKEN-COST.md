# Static token-cost follow-up: retrieval and caching matter

This follow-up counts literal source tokens for the same fixed corpus
in the [AST span qualification](README.md). It uses local
[tiktoken](https://github.com/openai/tiktoken) 0.12.0 with the
`o200k_base` encoding and ordinary-text encoding (no model or API
call). The initial tokenizer setup may fetch its public vocabulary
if it is not already cached.

## Observed source-token counts

OpenAI Python SDK commit `3e432ed070623e8b2ea7e131d06b297ca0d36b73`,
442 tracked Python test files, 10,250 function/class definitions,
same selection policy and literal source snippets as the prior study.
The following totals are **hypothetical static delivery scenarios**,
not measured requests or cached model billing.

| Delivery scenario | Tokens |
| --- | ---: |
| Read each entire source file once | 1,358,917 |
| Reread the entire containing file for every definition | 101,507,983 |
| Read each naive definition span once | 1,744,010 |
| Read each decorator-inclusive physical-line span once | 1,891,303 |

For a single selected definition, the median containing file was
4,857 tokens, and the median corrected span was 96.5 tokens.
The median per-definition fraction of the file was 1.974%; the
nearest-rank 95th percentile fraction was 22.667%. These are
equal-weighted definition statistics, not an observed retrieval
distribution.

But if every definition is requested, repeated/overlapping spans
consume about 39% more literal tokens in total than reading each file
once. The corrected spans also cost more than naive spans (which
failed the earlier structural preservation check). Context management
therefore needs to consider **which definitions are needed and
whether the containing source is already available**, not merely
minimize each isolated read. Retained file content, tool encoding,
conversation replay, and server-side cache behavior may differ
substantially from this static calculation.

## Reproduction

Obtain the pinned SDK checkout and its tracked test-file list using
the commands in the prior study.

```sh
python -m pip install tiktoken==0.12.0
python pilots/python-spans/token_cost.py /path/to/sdk files.txt
python -m unittest discover -s pilots/python-spans -v
```

The script emits aggregate counts and uses the same explicit source
list and byte budgets as the AST audit. The unit tests use a
deterministic length function to check counting semantics, including
overlapping parent/child spans; the real corpus run used the actual
tokenizer twice independently with identical counts.

This is not an Astra or other model-specific token measurement.
There is no evaluation of task correctness, actual model latency,
tool overhead, prompt/response tokens, content reuse, selective
retention, or price. No recommendation to remove an instruction
follows without a properly controlled task ablation.
