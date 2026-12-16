# Workflow smoke test (2026-12-16)

Two fresh assistants edited separate copies of the same pinned public
fixture. They had the same task:

> Rename the Reset button to “Reset fields” in English and “重置字段” in Chinese.
> No behavior change.

One dispatch also named the build command and generated artifact; the other
did not. Both first submissions changed only the bilingual source label
and its generated HTML, were byte-identical as full submitted trees, and
passed the same data-only grader. No correction turn was needed. The
following SHA-256 values pin the observed submitted files.

```text
80aa28dcc02ac8adc17c75ad4681371a5326bfacd25357cfdfcb1b5b37df22c4  web/app.js
7e7be529484771c75ce54749f6fa5e6992836c7ae02cd6c1a27f3bc3b1b2a978  docs/index.html
```

This is **not a blind or randomized experiment**: the cloud workspace was
shared, each condition had one run, independent access isolation was not
enforced, and no complete exposure traces or cost data were collected.
Neither success nor byte equality establishes that reminders help, do not
help, or save time. The useful result is that the frozen-snapshot handoff
worked on real assistant submissions, while the separate calibration still
rejects intentionally stale or unrelated changes. Formal rule-timing or
feedback-delay experiments remain future work.
