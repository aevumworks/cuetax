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
npm ci --ignore-scripts --omit=optional
node replay.mjs > actual.jsonl
node --test receipt.test.mjs
node receipt.mjs contract.json actual.jsonl
```

Receipt exit 0 means every supplied trace satisfies the structural policy,
1 means one or more do not, 2 is malformed. The bundled deliberately mixed
comparison exits 1. This tool reads only offline trace counts and markers.
