# Compaction cadence is not a request-size bound

An independent replay of [OpenAI Agents JS #3167](https://github.com/openai/openai-agents-js/issues/3167)
(with credit to the reporter for the initial reproduction), extended with
controlled retained-message counts, wrapper recreation, the whole 60-turn
input trace and a separate structural budget receipt. Real npm SDK 0.18.0
and 0.25.0; fictional model and compaction transport, tracing disabled.
No model calls or paid API, no semantic interpretation of compaction output.

| SDK / wrapper | Fictional retained user messages | Compactions | Last request items | Total request items |
|---|---:|---:|---:|---:|
| 0.18.0 default | all | 6 | 20 | 650 |
| 0.25.0 default | all | 1 | 100 | 2650 |
| 0.25.0 replay enabled | all | 6 | 70 | 2150 |
| 0.25.0 recreated with replay each turn | all | 1 | 100 | 2650 |
| 0.25.0 default | zero | 6 | 20 | 650 |
| 0.25.0 default | last 3 | 1 | 100 | 2650 |
| 0.25.0 replay enabled | last 3 | 6 | 23 | 800 |
| 0.25.0 recreated with replay each turn | zero | 6 | 20 | 650 |

A scheduled compaction is not proof of a bounded request. The independently
specified example policy requires one compaction each ten turns and at most
30 input items per request. It qualifies four of eight cases. The visible
user-message count is recorded separately; dropping user history is NOT a
recommended fix, nor is an opaque compaction item proof that meaning survives.
Production retention, semantic fidelity, actual tokens and billing require
separate evidence.

```sh
npm ci --ignore-scripts --include=optional
node replay.mjs > actual.jsonl
node --test receipt.test.mjs
node receipt.mjs contract.json actual.jsonl
```

Receipt exit 0 means every supplied trace satisfies the structural policy,
1 means one or more do not, 2 is malformed. The bundled deliberately mixed
comparison exits 1. This tool reads only offline trace counts and markers.

## Clean-install control

The first hosted replay failed because 0.18.0 statically imports
`@modelcontextprotocol/client` through its Node shim, although that package
is omitted with `--omit=optional`. A nested local installation initially
looked successful by resolving it from an ancestor node_modules. A genuinely
isolated clean install reproduced the hosted failure; including optional
dependencies passed all 480 turns with byte-identical observations. The fixture
now refuses ancestor node_modules before dynamic SDK imports. This is a strict
research prerequisite rather than a general monorepo policy or sandbox.

## Identity callbacks can also defeat retained-message replay

A second, actual 36-turn native SDK comparison activates a
`sessionInputCallback` from turn 11. A callback that simply returns the
same history and new items is distinct from a callback that drops one
post-compaction item. In 0.25.0, retained replay without a callback
compacts at 10/20/30 and ends with 42 request items. The identity
callback with replay enabled compacts only at 10 and ends at 52 items;
the dropping callback compacts only at 10 and ends at 51.
In 0.18.0, all three compact at 10/20/30, ending at 12/12/11.
The existing structural receipt with an illustrative 24-item ceiling
distinguishes completed periodic compaction from an input bound.

These are actual mock-model SDK observations; no live model or token
cost is measured. Identity callback behavior is a separate control
from wrapper recreation. Do not remove the history-coverage guard
to force compaction: filtered history is not necessarily safe to
compact. The existing locked local pilot installs both exact versions as npm aliases. No ancestor node_modules are allowed:

```sh
npm ci --ignore-scripts --include=optional
node callback-replay.mjs 0.25.0
node callback-replay.mjs 0.18.0
```

[0.25.0 observation](callback-observed-025.json) · [0.18.0 observation](callback-observed-018.json).

A transient callback clarifies the boundary: on 0.25.0 an identity
callback used **only at the normally scheduled 20th turn** defers
compaction to 21 and then 31; applying the identity only at turn 11
preserves 10/20/30. Dropping a visible item only at turn 20 also
defers to 21/31 after the callback is removed. This distinguishes
persistent callback suppression from a missed eligibility opportunity,
not a permanent inability to compact after any callback. The fixed
24-item example policy still fails, even when cadence resumes.
No callback that intentionally filters context should be bypassed
merely to force a scheduled compaction.
