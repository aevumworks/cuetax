# A green job is not proof of complete CI execution

An explicit release gate should keep its required matrix and required
steps separate from the observed jobs. A missing platform, cancelled
runner, or optional integration step skipped inside a successful job
must not be silently counted as passing.

This offline pilot preserves normalized public GitHub Actions job/step
statuses from two real runs, observed December 27, 2026 (Beijing time).
The expected job roster and selected required steps were transcribed
from each corresponding pinned workflow source, not inferred from which
jobs happened to pass:

| Public run | Declared jobs | Verified by selected job/step receipt | Result |
| --- | ---: | ---: | --- |
| [BatchReceipt 51974176209](https://github.com/aevumworks/batchreceipt/actions/runs/51974176209), [workflow](https://github.com/aevumworks/batchreceipt/blob/2019d2ca2032b49d5579bd706d7e207d301dfdc5/.github/workflows/test.yml) | 6 | 5 | Exit 1, macOS 3.12 cancelled before execution |
| [PackReceipt 51978483455](https://github.com/aevumworks/packreceipt/actions/runs/51978483455), [workflow](https://github.com/aevumworks/packreceipt/blob/536cca0f89490f13018a110ccd1989cfa2041530/.github/workflows/test.yml) | 3 | 3 | Exit 0, selected steps successful |

```sh
python -B pilots/release-context/ci_matrix_receipt.py pilots/release-context/ci-matrix-observed.json --case 0
python -B pilots/release-context/ci_matrix_receipt.py pilots/release-context/ci-matrix-observed.json --case 1
```

The first command intentionally exits 1. Tests also change the second
snapshot to an otherwise green job with a skipped required step,
remove a job, duplicate a job, and substitute a different run/commit
identity; none is accepted. Duplicate names/IDs and mismatched identities
are unavailable (exit 2); complete but nonpassing or missing required
statuses exit 1. Normal snapshots use one approved `plan` and one
`observation` object rather than the array of historical examples.

This is a **status receipt**, not a test quality or platform execution
attestation. A completed successful step may still skip individual tests;
the underlying test-level receipt is separately necessary. The snapshot
records the commit used to query the CI service, not a cryptographic
binding to the runner. The operator must independently obtain the
correct complete job list and approve the expected matrix; fabricated,
stale or truncated records are not authenticated. No release, retry or
external request is performed by this offline tool.
