# Is an executable rule actually exercised?

Replacing a prose rule with a CI check is useful only if the check is
capable of rejecting a plausible wrong independently observed state.

In [BatchReceipt's exact-stage feature](https://github.com/aevumworks/batchreceipt/commit/144f0ef3c590e4542e371037becfcc905028cedf),
the declared regular-file inventory must be complete and there must be
no unsupported directory links or special entries. The original 50-test
core suite passed. A controlled, one-line hypothetical mutation removes
only the unsupported-entry condition from the final acceptance predicate.
The actual production source did not contain that mutation.

Two additional tests, [introduced in the subsequent source commit](https://github.com/aevumworks/batchreceipt/commit/0f4101d5ee210b260faad755a2e95026675d9c55),
hold all declared regular files correct while placing either an extra
directory symlink or a FIFO in the synthetic stage. These distinguish
the missing independent condition from the ordinary missing-file check.

On a Linux host with Git, Python 3.12, directory symlinks and POSIX FIFOs
available, clone BatchReceipt with both pinned commits available:

```sh
git clone https://github.com/aevumworks/batchreceipt.git ../batchreceipt
# Run from the CueTax checkout; adjust the path to the BatchReceipt source repository.
python pilots/release-context/executable_rule_pressure.py ../batchreceipt
```

The script exports the pinned earlier commit into four separate temporary
folders, changes only the chosen predicate in two folders, and copies
only the expanded exact-stage test file into two. It runs the actual
complete Python core suite; skips or unexpected counts/failures mean
the experiment is unverified. No mutation is pushed or installed.

| Test set | Correct source | Hypothetical missing condition |
| --- | --- | --- |
| Original (50) | 50 pass | 50 pass |
| Expanded (52) | 52 pass | 50 pass, 2 fail |

This is a selected mutant, not a random sample or general mutation
coverage estimate. It shows why one particular prose rule warrants
a test that isolates its own behavior before moving it to executable
enforcement. A surviving mutant may also be equivalent or redundant;
do not infer an untested defect merely from survival. There are no
model calls, no measured instruction-token savings, and no agent
treatment-effect claim. The original and updated real source retain
the gate, and the two synthetic unsupported entries are never opened
or sent anywhere.
