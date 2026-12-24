# Start an instruction audit with a declared inventory, not deletion

This optional read-only qualification inventories explicitly named
Markdown files and identifies repeated CommonMark paragraph inline
content across different files. It reports per-file UTF-8 source byte
counts, paragraph counts, duplicate group locations and repeated inline
occurrence bytes. No instruction text is embedded in the output, although
file names, positions and sizes may still be sensitive.

```sh
python -m pip install markdown-it-py==3.0.0
python pilots/inventory/check.py ROOT scope.json --min-inline-bytes 40
python -m unittest discover -s pilots/inventory -v
```

The scope JSON is a nonempty array of distinct relative .md paths under
ROOT. No recursive discovery or blanket workspace access occurs inside
the checker. It rejects missing files, linked entries, traversal or files
above 1 MiB (maximum 500 files). It uses exact CommonMark inline content
of paragraphs, not raw source slicing, headings, fenced code blocks,
HTML or semantic similarity. By default paragraphs shorter than 40 UTF-8
bytes are omitted from duplicate grouping. Multiple occurrences in one
file alone do not produce a cross-file group. For a group with k
occurrences the metric is (k − 1) times its inline content length.
This is **not** a measure of removable source bytes or model tokens.

## Actual public skills inventory

The pinned official [Google Antigravity Python SDK source](https://github.com/google-antigravity/antigravity-sdk-python/tree/97c5c53d0741c601ea8c2401497cad3b5ee8dc98)
provides a real instruction corpus. The explicit scope is its 28 tracked
Markdown files under skills/google-antigravity-sdk. The repository and
scope were fixed before applying the default 40-byte cutoff.

```sh
python pilots/inventory/check.py /path/to/pinned-sdk \
  pilots/inventory/antigravity-scope.json | diff -u pilots/inventory/antigravity-observed.json -
```

With markdown-it-py 3.0.0 and CPython 3.12.16:

| Evidence | Count |
| --- | ---: |
| Selected Markdown files | 28 |
| Raw UTF-8 source bytes | 110,524 |
| CommonMark paragraphs | 357 |
| Cross-file exact inline groups of at least 40 bytes | 1 |
| Repeated inline occurrence bytes | 135 |

This is a negative control for naive deduplication: the specified literal
paragraph audit suggests very little repetition compared with the
total source size, even before checking whether duplicates are necessary
for standalone retrieval. It does **not** establish a 135-byte saving,
that remaining documents are efficient, or the opposite. Code blocks,
paraphrases, boilerplate shorter than the cutoff, and semantic
redundancy are outside this count. No user code, skill instructions,
model or agent was executed. No upstream issue or deletion was proposed.

Use the inventory to nominate specific claims for independent review and
a measured qualification or controlled ablation, not to decide which
instruction text to erase automatically.
