# Protect instruction paths before opening a PR

A real maintenance task exposed a scope mistake: three Linger PRs had
otherwise useful code and tests but changed a protected `AGENTS.md`.
The maintainer requested reverting the instruction-file changes and keeping
one clean commit. Instead of adding another reminder to the agent context,
use an executable check against the exact proposed Git tree.

## Use with an existing local repository

```sh
python -S -B pilots/release-context/protected_tree_receipt.py /path/to/repo \
  FULL_APPROVED_COMMIT_OR_TREE FULL_CANDIDATE_COMMIT_OR_TREE --basename AGENTS.md
```

The policy selects explicit case-folded basename components anywhere in the
Git tree. Added, removed, renamed, mode-changed and content-changed protected
entries fail, even if an ordinary text comparison would miss the difference.
The comparison uses exact Git object IDs, not a mutable branch, worktree
contents, line counts or potentially filtered diff output. Exit 0 means the
selected entries match, 1 means a discrepancy and 2 means invalid/unavailable.
Only the selected path locations and statuses are reported.

Use on trusted, settled local repositories. This does not read blobs, touch
the index or infer rules from text, nor does it establish policy approval.
Submodule internals, history between snapshots, untracked files, and other
unselected instructions are outside scope. A basename is literal rather than
a glob; the case-fold policy is an explicit conservative choice.

## Reproduced actual public revisions

The seven exact tree IDs are tied to the public
[Linger PR #2065](https://github.com/simplexai-labs/linger/pull/2065),
[#2066](https://github.com/simplexai-labs/linger/pull/2066), and
[#2067](https://github.com/simplexai-labs/linger/pull/2067) revisions at
2026-12-29. Each base and proposed tree contained 25 selected instruction
entries. Reconstructing all seven complete public tree inventories using
native Git `mktree --missing` proved exact tree identities without retrieving
any source blob contents or creating working trees.

| PR | Previous protected-path check | Corrected protected-path check |
| --- | --- | --- |
| 2065 | Fail: apps/desktop/AGENTS.md changed | Pass: all 25 unchanged |
| 2066 | Fail: apps/web/AGENTS.md changed | Pass: all 25 unchanged |
| 2067 | Fail: apps/node-services/src/agent/AGENTS.md changed | Pass: all 25 unchanged |

The [observed output](protected-tree-observed.json) contains all exact tree
pins. To repeat the public replay, download complete recursive JSON inventory
files named with those tree IDs from
`https://api.github.com/repos/aevumworks/linger/git/trees/TREE_ID?recursive=1`,
then run:

```sh
python -S -B pilots/release-context/protected_public_tree_replay.py /path/to/inventories
```

Every reconstructed tree is checked against the independent pinned hash.
Neither PR acceptance nor CI success is implied by this path-policy result.
Six native regression tests cover file contents, working-vs-Git scope,
case-changing rename, mode-only change, nested path names, malformed input
and altered inventory metadata. No AI model or provider API was used.

```sh
cd pilots/release-context
python -S -B -m unittest test_protected_tree_receipt -v
```
