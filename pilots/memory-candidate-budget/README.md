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

## A visible heading is not proof of a visible section

A distinct native replay reads the exact same two source file digests
from Linger main commit
[e92271cf](https://github.com/simplexai-labs/linger/tree/e92271cf705a6ddd71437a052c9c9be1aaae30f4).
The coordinator builds `memory_sections` from persisted memory before
clipping `previous.memory`; the independent `applyMemoryEdits` helper
then applies edits to the original, not the clipped preview. We execute
the actual clipping and edit helpers on fictional documents, with
an isolated export of the existing parser solely for observing exact
section boundaries.

```sh
python -S -B pilots/memory-candidate-budget/replay_visibility.py /path/to/linger
```

All seven scripted edit examples fit the original staged byte cap and
the clipped previews fit their assigned budgets. Yet a full heading
inventory can advertise a section whose original content is absent,
or a clipped single section can retain its heading while losing the
tail. The original helper would apply all seven syntactically valid
edits. An experimental **complete-section visibility gate** refuses
four ambiguous/destructive examples: hidden replace, hidden delete,
partial section replace and duplicate heading replace. It accepts
a fully visible replacement, visible recent-section replacement and
an unused new heading. The refused fictional markers remain intact.

[Recorded native observations](visibility-observed.json).
This is a local helper composition study, not an actual model output,
production consolidation run, authorization decision or proof that
all edits to visible sections are safe. The gate only establishes exact
unique prior-section visibility; it does not verify truth, relevance,
intent or semantic retention. No upstream patch is claimed.

### Reuse the independent structured visibility receipt

```sh
cd pilots/memory-candidate-budget
python -S -B visibility_receipt.py visibility-prior.json visibility-visible.json visibility-edits.json --require-prior-sha256 aacdbeadf39318d2a5fcafde067353dc499a59734a0008bf56b268f3e40f5d02 --require-visible-sha256 78a908980a0adc46e613a7546fa4eb62c5e3dd1904933c10dcb92250a16df2d9
python -S -B -m unittest test_visibility_receipt -v
```

The example returns 1 because the earlier section is absent from the
visible capture, even though the current section qualifies. Supply the
actual structured section roster from your own parser for both persisted
prior memory and the exact preview delivered to the model; bind both
independently approved capture bytes to the same checkpoint. The receipt
compares exact section line sequences (including blank lines and Unicode)
and headings, not just heading membership. A duplicate heading, partial
section, missing prior or existing add target is refused; raw heading
aliases are unavailable rather than silently normalized. A new unused
heading or uniquely and exactly visible existing section qualifies only
for this narrow evidence check.

The actual seven-case Linger helper replay now independently feeds the
structured receipts from the native parser into this verifier and checks
that verdicts agree. Reports contain edit ordinals, classification and
capture SHA-256 values, never memory text. They do not parse arbitrary
Markdown, establish completeness of supplied captures, validate the
proposed edit content, execute edits, prove semantic retention or
authorize replacement/deletion. No approval or retry is inferred.
