# A green local test can be checking the wrong candidate scope

This real regression in our own PackReceipt project illustrates a limit
of replacing repository instructions with tests: the executable check
must observe the same candidate membership as the later build. This is
not an agent-treatment experiment and does not establish whether any
particular written instruction would have prevented the omission.

Three exact public source commits:

- [4527844](https://github.com/aevumworks/packreceipt/tree/4527844e53a65da4aab03f601b7e80e47e06e6ec): source before the SQLite rowid feature.
- [bfe2a62](https://github.com/aevumworks/packreceipt/tree/bfe2a6265997a8ebe5262b46d4832c11f460e279): adds the code, test and guide but omits them from the explicit release manifest.
- [b993d68](https://github.com/aevumworks/packreceipt/tree/b993d689c69bc94d36402b13f30e11c2703f1810): corrects only the manifest.

The native Linux CI [first run](https://github.com/aevumworks/packreceipt/actions/runs/51880099347)
executed the new SQLite test successfully but failed the source-scope
equality check. All three [correction jobs](https://github.com/aevumworks/packreceipt/actions/runs/51880596003)
then passed both tests.

## Independent local replay

CPython 3.12.16, actual Git index and actual
`tests/test_repro_build.py` from the pinned own repository. In a disposable
clone we applied exactly the feature diff, keeping the three new files
untracked initially. The working-file bytes did not change when we
staged the feature. Only the Git index changed. The existing manifest
validation reads the index with `git ls-files`.

| Candidate membership | Explicit manifest entries | Scoped tracked files | Actual source-scope result |
| --- | ---: | ---: | --- |
| Feature files present, not yet staged | 74 | 74 | pass |
| Same feature bytes, staged | 74 | 77 | fail (3 omissions) |
| Same feature, staged corrected manifest | 77 | 77 | pass |

All three local runs executed the three tests in the reproducible build
test file. The first and third succeeded, the middle failed exactly one.
The final staged tree was byte-identical to the published correction tree
`dbd9c10ea4a26c1db721ba0bc44894db07df6fd2`. The three missing paths
were the SQLite rowid guide, review script and regression test, not
private files or unexpected workspace content.

## Reproduce (disposable clone only)

```sh
git clone https://github.com/aevumworks/packreceipt.git
cd packreceipt
base=4527844e53a65da4aab03f601b7e80e47e06e6ec
feature=bfe2a6265997a8ebe5262b46d4832c11f460e279
fixed=b993d689c69bc94d36402b13f30e11c2703f1810
git checkout --detach "$base"
git diff --binary "$base" "$feature" | git apply
python -m unittest discover -s tests -p test_repro_build.py -v
git add README.md examples/SQLITE-ROWID-REVIEW.md examples/sqlite_rowid_review.py tests/test_sqlite_rowid_review.py
# Expected failure; do not interpret as a failed SQLite implementation.
python -m unittest discover -s tests -p test_repro_build.py -v
git show "$fixed:RELEASE-FILES.txt" > RELEASE-FILES.txt
git add RELEASE-FILES.txt
python -m unittest discover -s tests -p test_repro_build.py -v
git write-tree
git rev-parse "$fixed^{tree}"
```

The staged tree should equal the last Git tree. Install the pinned
repository's optional wheel-build dependencies if needed for the
optional staging-wheel test; the actual source-scope test requires Git.
The commands run only code from our own pinned public project.

**Practical implication:** before claiming an implementation is ready,
stage the intended candidate files or freeze the exact candidate tree,
then execute the membership-aware tests. A passing check before the
membership is finalized cannot certify the final submission. This is a
precondition for an objective evaluator, not evidence that more prose
or more tokens improves task success.
