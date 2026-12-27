# The same workflow run can have more than one effective result

The exact public BatchReceipt commit
`79fc095134d5aa04098e8e3b7d76b06140ae5a68`, workflow run
`52029317236`, has two terminal attempts. The [first attempt](https://github.com/aevumworks/batchreceipt/actions/runs/52029317236/attempts/1)
reported failure after two macOS jobs were cancelled before any named
steps. The [second attempt](https://github.com/aevumworks/batchreceipt/actions/runs/52029317236/attempts/2)
reported success. These are not separate commits and neither historical
result should be silently substituted for the other.

[GitHub's attempt-scoped job API](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt)
and the corresponding attempt run endpoints returned six jobs for each
attempt. This fresh public capture retains only the relevant run, job,
timestamp and step metadata in [the replay fixture](ci-attempt-observed.json).
All 12 job IDs differ, and the API reports `run_attempt: 2` for each
of the six second-attempt jobs. Yet four jobs in that effective view
have exactly the earlier start and completion times, before attempt 2
started at 00:25:16 UTC. Only the two macOS jobs started within the new
attempt. A new job ID or run_attempt alone therefore does not establish
fresh execution. [GitHub documents reuse on partial reruns](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs).

The existing run-level input remains valid. An optional plan field
`attempt` binds a positive integer attempt, validated against the
run and job metadata plus the exact approved commit. Each actual
passing job is categorized by observed timestamps: completed before
the selected attempt, started within it, or unknown. This describes
the supplied metadata, not cryptographic provenance or an independent
proof that every test ran.

```sh
python pilots/release-context/ci_matrix_receipt.py pilots/release-context/ci-attempt-observed.json --case 0
python pilots/release-context/ci_matrix_receipt.py pilots/release-context/ci-attempt-observed.json --case 1
```

| Attempt | Required jobs and named steps pass | Passed within attempt | Passed before attempt |
| --- | ---: | ---: | ---: |
| 1 | 4/6 (not accepted) | 4 | 0 |
| 2 | 6/6 (accepted effective matrix) | 2 | 4 |

For a separate requirement of fresh execution, set
`"require_fresh": true` in an explicitly attempt-pinned plan.
The same attempt-2 snapshot then fails that stricter requirement
without falsely claiming its effective six-job matrix failed.
Missing or ambiguous passing-job timestamps make strict review
unavailable. An attempt-1 observation evaluated against the
attempt-2 plan exits 2 instead of claiming attempt 2 failed.
Default effective matrix gates remain unchanged. This does not
authorize retries, change any release gate, authenticate downloaded
metadata, or prove the absence of skips inside named steps.

```sh
python -m unittest discover -s pilots/release-context -p 'test_ci*receipt.py' -v
```
