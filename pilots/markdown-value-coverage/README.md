# JSON presentation: value roster coverage

A readable tool result can silently omit values before the next reviewer sees
them. [Gemini CLI #31208](https://github.com/google-gemini/gemini-cli/issues/31208)
describes the comma-separated key-set comparison. The issue author already
has a fix planned; this is separate local evidence, not a competing upstream PR.

The native public renderer from commit
[4b0312ccb8e6](https://github.com/google-gemini/gemini-cli/blob/4b0312ccb8e66991d2d927894b1baf2eaf4c3268/packages/core/src/utils/markdownUtils.ts)
is read from an exact pinned local file and executed with synthetic inputs.
Two sets of four simple tokens are partitioned into comma-containing keys
in all 8 ways. Pairing the partitions gives 128 input arrays. Each scalar
has a unique, independently known ASCII marker. The observation checks
each marker's presence and multiplicity. The native table output retains
all markers in 16/128 cases; 112 cases omit markers, 216 in total.
A controlled route uses exact sorted key arrays, producing a native table
only for equal key sets, and renders differing objects separately with
the same native renderer. All 128 control outputs preserve every marker.

This demonstrates a narrow value-coverage property, not a general Markdown
parser, rendered visual equivalence, preservation of key identity or all
JSON types, nor a claim that an upstream fix shipped. No API or real user
data. Tests cover reordered keys and distinct missing, duplicate and extra
marker verdicts. Run `node --test pilots/markdown-value-coverage/reference.test.mjs`.
The native replay is reproducible using the source file linked above and
`node pilots/markdown-value-coverage/replay.mjs reviewed-markdown-utils.ts`;
the script refuses any file whose SHA-256 differs from the reviewed source.
