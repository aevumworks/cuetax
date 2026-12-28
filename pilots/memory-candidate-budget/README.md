# Consolidation byte-budget preflight without increasing the cap

[Linger #1972](https://github.com/simplexai-labs/linger/issues/1972)
reports an exhausted memory consolidation checkpoint after model edits
exceeded the output byte limit. We independently replayed the actual
budget functions and section edit function from public Linger source
commit [208d2572697c2f079ab133e57a76dcec3351293f](https://github.com/simplexai-labs/linger/tree/208d2572697c2f079ab133e57a76dcec3351293f)
with Node 24.24.0. No service, account, model or user memory is accessed.

A fictional 131,072-token context yields a 49,152-byte memory budget.
The actual 6,017-byte add-section operation is rejected at 44,183 bytes
(previous headroom 4,969), and at 49,152 bytes (headroom zero), yet
accepted at 49,153 bytes (headroom 24,576). At 200,000 bytes it again
cannot grow. This discontinuity is a measured behavior of the selected
functions, not proof that a production retry will succeed or that
raising the cap is safe. The adaptive input cap is separately 4,096
bytes in one control; the builder clips prior memory and candidate
extractions, so the two limit values alone do not demonstrate actual
input overflow. [Recorded native observations](linger-observed.json).

Replay from a local checkout of the exact audited source, with Node 24:

```sh
python -S -B pilots/memory-candidate-budget/replay_linger.py /path/to/linger
```

The replay reads and checks the exact two source SHA-256 digests and
executes selected budget functions/section code locally. No Linger
source is redistributed in this project.

## Explicit alternatives instead of automatic trimming

```sh
python -S -B pilots/memory-candidate-budget/try_review.py
python -S -B pilots/memory-candidate-budget/review.py approved.json prior.md variants/ --require-plan-sha256 HEX
```

The separately approved plan contains the prior byte SHA-256, exact
max_memory_bytes, and a list of explicitly approved complete candidate
IDs, priorities and byte hashes. Each ID names an ordinary UTF-8
`<id>.txt` in the caller-selected variants folder. No files are written.
The read-only selector checks actual complete bytes rather than
estimating token counts; among fitting candidates, highest declared
priority wins (then fewer bytes and lexical ID). It never silently
truncates, drops a section, resets a retry-counter or promotes the prior
unchanged text unless that exact candidate was included.

Seven actual CLI cases illustrate approved full vs compact variants,
an explicitly approved unchanged outcome, absence of an approved fit
wrong plan pin and candidate substitution. An unavailable result is not permission to delete
memory or raise the cap. The tool does not judge the truth, semantic
retention, privacy or suitability of candidate memory, or prove that
a prompt will fit a model context. No upstream PR or production repair
is claimed.

## Require explicitly protected prior text before selecting

The optional plan member `required_ranges` lists approved, nonoverlapping
complete-line byte ranges of the pinned prior file:
`[{"offset":123,"size":28,"sha256":"..."}]`. Offsets and sizes refer to
bytes, not Unicode character counts. Every range must contain valid UTF-8
and match its separately supplied SHA-256. Up to 32 unique ranges are
supported. Candidate acceptance checks each exact range's text occurs
once at a line boundary, retaining the original line break bytes if
included. Duplicate, missing or inline-only matches are not qualified.
The candidate selector then ranks only variants that pass **both** the
byte budget and this explicit preservation requirement.

```sh
python -S -B pilots/memory-candidate-budget/try_retention.py
python -S -B pilots/memory-candidate-budget/retention_checks.py
```

The six CLI controls include a higher-priority, smaller variant that
drops a protected Chinese line, an inline excerpt, a duplicate and a
candidate missing the original final newline. The exact retained variant
wins instead. If no approved qualified candidate fits, no candidate is
selected. The byte-only plan intentionally has different behavior.
An independent byte-start enumeration checks thousands of small
Unicode/ASCII line-boundary cases. Results contain only ordinal
diagnostics, never protected text.

This is bounded evidence about explicit text retention, not proof that
the candidate retains context, intent, truth or all important facts.
It cannot distinguish a quotation from a genuine memory section and
must not be used as automatic deletion/rewrite authorization.
