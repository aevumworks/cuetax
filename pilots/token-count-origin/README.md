# Token-count provenance: zero is not proof of a count

An agent choosing whether to compress a prompt needs to know whether the
reported number came from a local heuristic, a provider response, or a
fallback after a failed remote request. The pinned Gemini CLI
[tokenCalculation.ts](https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/packages/core/src/utils/tokenCalculation.ts)
uses all three paths. An absent total in a successful-shaped response
returns zero, while an exception falls back to a local estimate.

Actual Node 24 execution of the pinned TypeScript module, with a fictional
countTokens transport and a no-op logger, produced these controls:

| Request / transport | SDK-returned count | Captured origin |
|---|---:|---|
| Four ASCII characters | 1 | local |
| Top-level image / 789 | 789 | remote |
| Nested tool image only | 3,001 | local |
| Top-level image / exception | 3,000 | local after error |
| Top-level image / missing total | 0 | unverified remote result |
| Top-level image / explicit zero | 0 | remote |

These are synthetic transport observations, not actual provider token counts,
billing measurements, API usage or an upstream bug claim. Whether a local
estimate is acceptable is a caller policy. A claimed provider zero without
a captured numeric return is rejected even when local estimates are allowed.

## Independent receipt

```sh
node pilots/token-count-origin/receipt.mjs contract.json observation.json APPROVED_CONTRACT_SHA256
```

The contract is `{"schema":"cuetax.token-count-origin.v1","request_sha256":"…","limit":10000,"require_remote":true}`.
Use the exact bytes of the normalized request representation
(e.g. JSON.stringify of the model and content parts) for its SHA-256.
Independently capture the logical request and actual transport request
digest using the same canonicalization. The observation contains
`request_sha256`, `remote_calls` (0 or 1), `remote_request_sha256` (null
if no call), `remote_result` (object with status not_called/error/returned
and count number or null), and `returned_count` (integer or null).
An exact remote count requires a matching returned number and a bound
actual outgoing request. A remote result that changes at the caller
boundary, a missing count, a wrong request digest, and an over-budget
count all fail. Exit 0 = policy match, 1 = mismatch, 2 = invalid evidence.

Use own trusted JSON captures (not arbitrary model-produced manifests);
the CLI does not authenticate the observer, reject duplicate JSON keys,
or certify a provider's tokenization. No request bodies are printed.

## Reproduce

```sh
curl -fsSL https://raw.githubusercontent.com/google-gemini/gemini-cli/65067659da4db7a7f354379b7aa118b3cf2b749a/packages/core/src/utils/tokenCalculation.ts -o tokenCalculation.ts
node pilots/token-count-origin/replay.mjs tokenCalculation.ts
node --test pilots/token-count-origin/receipt.test.mjs
```

[Recorded twelve native cases](observed.json); 6 meet their stated policy,
6 fail. The source hash is checked before execution.
