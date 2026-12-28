# Configuration update receipts: preserve unrelated variables and bytes

[Gemini CLI #31085](https://github.com/google-gemini/gemini-cli/issues/31085)
describes a workspace configuration rewrite that can lose unrelated
configuration. This experiment executes the exact pinned
`formatEnvContent` and the non-sensitive file-writing branch from public
source 65067659, with actual dotenv 17.1.0, synthetic fixture files, and
an injected temporary path. No authentication, secret store, extension
installation, model, or user configuration is touched.

In 14 synthetic cases, 12 first writes fail an independently stated
preservation contract: five change unrelated values, three change the
requested target, and four preserve parsed values but rewrite
unapproved bytes (including comments/CRLF). The second write with a
Windows-style path containing a literal backslash-n rejects because
the first write created a newline. Independent one-line append controls
pass. This is an isolated writer replay, not an upstream patch or full
extension lifecycle test. See [observed results](observed.json).

## Read-only receipt for non-secret test configurations

The checker uses the actual pinned parser, compares unrelated parsed
keys and values, checks the requested target, and ensures the original
bytes outside an independently approved one-span replacement remain exact.
It does not mutate files or output any names or values. It does not
validate shell semantics, duplicate key meaning, the actual environment,
or the source of the authorization. Do not supply credentials or real
secret files. Use settled test snapshots only.

Obtain the trusted dotenv 17.1.0 package (npm tarball SHA-256
`73ae178cde2f79cfe645636021639a78667095e823b20195a5fd01177d34dda9`)
and extract it into a temporary folder. The directory containing its
package.json is the first argument. The contract JSON is an approved
source hash, zero-based half-open **byte** offsets, target name and
desired non-secret string, or null for deletion. For an append at EOF,
both offsets are the original byte length. Example contract:
`{"source_sha256":"APPROVED_PIN","start":14,"end":14,"target":"DEMO_TARGET","value":"demo"}`.

```sh
node pilots/env-mutation/receipt.mjs /path/to/package before.txt after.txt contract.json
```

Exit 0 exact under this contract, 1 mismatch, 2 invalid input. Inputs
must be strict UTF-8, each at most 4 MiB, with offsets on character
boundaries. The checksum is of the original bytes; provide an approved
value, not a digest computed after the mutation.
