# File version identity is not proof a reader has received a line range

The [verified definition reader](README.md) reports an original file
hash and a selected physical line span. A reader that received a
fragment cannot infer possession of the whole file from that hash.

This is a small explicit delivery-accounting experiment, not a
model-memory, cache-hit, token-count or agent-performance study.
[RepoContext's reuse receipts](https://github.com/Berthapp/RepoContext#reuse-receipts-vs-full-file-possession)
describe this distinction directly; this experiment is not a novelty
claim or an implementation of that project's cache.

## Actual local replay

We used the pinned public BatchReceipt
[`examples/test_pdf_tag_text_receipt.py`](https://github.com/aevumworks/batchreceipt/blob/72b71f347ad9b802ed778576f3dfbfba8a33a94d/examples/test_pdf_tag_text_receipt.py)
(blob `8b2d8b4b1b9aba8659e8cd0c07b3652cd77686b2`),
with the checked-in CueTax AST reader. Every selected definition was
actually read and verified by the CLI before the simulated delivery
decision. The sequence was:

1. Reader A, epoch 1 receives outer method (lines 42–65).
2. Same reader requests nested method (49–51).
3. Same reader requests another method (15–37).
4. Same reader requests the outer method again.
5. New epoch receives nested method again (previous receipts ineligible).
6. Edited snapshot requests outer method (same path, different hash).
7. Reader B requests nested method in the edited snapshot.

The modified copy is a synthetic trailing comment; the original
remains unchanged. Receipts describe only explicit delivery within
the exact reader, epoch, logical path and file version. They do not
prove that a remote model processed or retained those bytes.

| Policy | Deliveries | Reuse notices | Source UTF-8 bytes | Serialized JSON envelope bytes |
|---|---:|---:|---:|---:|
| Definition reads without reuse | 7 | 0 | 6,485 | 9,436 |
| Definition reads with range receipts | 5 | 2 | 4,746 | 7,317 |
| Whole file once per context/version | 4 | 3 | 13,288 | 15,429 |

Two actual executions produced identical counts. JSON counts include
the complete selected reader response and our explicitly defined
reader/path/epoch envelope plus reuse notices; the whole-file case
uses a comparable simple envelope. They exclude request strings,
transport framing, any model-specific tokenizer and server caching.
This is a transfer-size comparison for the declared seven-request
sequence only. The exact reader still executes all seven lookups in
the pilot, so this is not a compute-time speedup.

An independent eight-case interval control verifies containment and
adjacent coverage; refuses a one-line gap, an uncovered whole-file
claim, different reader, epoch, path or version. Unknown or reset
context must not reuse an earlier reader's receipts. A real harness
must control the delivery acknowledgments and context invalidation;
the pilot does not connect to Drive or any live agent.

## Reproduce

Save the script as `range_reuse_replay.py` beside the existing
`pilots/python-spans/definition_read.py` and `audit.py`, download the
pinned public test file above to a separate local location, and pass
its path. The code reads the file but does not execute it.

```python
"""Offline range-delivery accounting, not a model-memory measurement."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from definition_read import load
from audit import physical_lines


def covered(receipts, key, first, last):
    if not 1 <= first <= last:
        raise ValueError("invalid range")
    cursor = first
    for a,b in sorted(receipts.get(key, [])):
        if b < cursor:
            continue
        if a > cursor:
            break
        cursor = max(cursor,b+1)
        if cursor > last:
            return True
    return False


def controls():
    key=("reader-a","epoch-1","a.py","hash-1")
    receipts={key:[(1,5),(6,10),(12,15)]}
    assert covered(receipts,key,3,4)
    assert covered(receipts,key,2,10)
    assert not covered(receipts,key,1,15)
    assert not covered(receipts,key,1,100)
    for i,new in enumerate(("reader-b","epoch-2","b.py","hash-2")):
        other=list(key)
        other[i]=new
        assert not covered(receipts,tuple(other),3,4)
    return 8


def get_response(path, name):
    raw=subprocess.check_output([sys.executable,str(Path(__file__).with_name("definition_read.py")),
                                 str(path),"--name",name],text=True,encoding="utf-8")
    return json.loads(raw)


def visible_bytes(envelope,response):
    return len((json.dumps({**envelope,"response":response},ensure_ascii=True)+"\n").encode("utf-8"))


def main():
    source=Path(sys.argv[1])
    logical="examples/test_pdf_tag_text_receipt.py"
    outer="ActualTagTextReceiptTests.test_tag_only_change_fails_and_untagged_is_unverified"
    inner=outer+".call"
    other="TagTextContractTests.test_incomplete_or_diagnostic_results_do_not_match"
    with tempfile.TemporaryDirectory() as tmp:
        edit=Path(tmp)/source.name
        edit.write_bytes(source.read_bytes()+b"\n# synthetic edit for version control\n")
        requests=[
            ("A","1",source,outer),("A","1",source,inner),("A","1",source,other),
            ("A","1",source,outer),("A","2",source,inner),("A","2",edit,outer),
            ("B","2",edit,inner),
        ]
        for policy in ("definition_no_reuse","definition_range_reuse","whole_file_per_context"):
            receipts={}
            payload=visible=deliveries=reuses=0
            for reader,epoch,path,name in requests:
                response=get_response(path,name)
                text,sha,_=load(path)
                assert sha==response["source_sha256"]
                key=(reader,epoch,logical,sha)
                envelope={"reader":reader,"epoch":epoch,"path":logical}
                first,last=response["start_line"],response["end_line"]
                reuse = policy!="definition_no_reuse" and covered(receipts,key,first,last)
                if reuse:
                    reuses+=1
                    visible+=visible_bytes(envelope,{"source_sha256":sha,"start_line":first,
                                                       "end_line":last,"reuse":True})
                    continue
                if policy=="whole_file_per_context":
                    response={"source_sha256":sha,"start_line":1,"end_line":len(physical_lines(text)),
                              "source":text}
                deliveries+=1
                payload+=len(response["source"].encode("utf-8"))
                visible+=visible_bytes(envelope,response)
                receipts.setdefault(key,[]).append((response["start_line"],response["end_line"]))
            print(json.dumps({"policy":policy,"requests":len(requests),"delivered":deliveries,
                              "reuse_notices":reuses,"raw_source_bytes":payload,"visible_json_bytes":visible}))
    print(json.dumps({"interval_controls_passed":controls()}))


if __name__=="__main__":
    main()
```

## Offline receipt checker

The reusable `range_receipt.py` command accepts a JSON object with
one request and a list of externally declared delivered-range
records. It does not read the named source path or maintain a cache.

```json
{
  "request": {
    "reader": "A", "epoch": "1", "path": "demo.py",
    "source_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
    "start_line": 1, "end_line": 6
  },
  "delivered": [
    {
      "reader": "A", "epoch": "1", "path": "demo.py",
      "source_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
      "start_line": 1, "end_line": 2
    },
    {
      "reader": "A", "epoch": "1", "path": "demo.py",
      "source_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
      "start_line": 4, "end_line": 6
    }
  ]
}
```

    python pilots/ast-read-boundaries/range_receipt.py request.json

This invented receipt reports `missing_ranges: [[3,3]]` and
`covered_by_declared_receipts: false`. A fully covered requested
interval exits 0; any gap exits 1; malformed input or unsupported
budget exits 2. Intervals are inclusive one-based physical lines.
All four identity fields must match exactly; the path is an opaque
caller-defined identity, not normalized or opened. Duplicate member
names are rejected. The limits are 4,096 delivered receipts, 2 MiB
JSON input, and positions at most 1,000,000.

The checker reports only coverage **given the caller's declarations**,
not actual source possession, reader memory, a verified hash, implicit
whole-file delivery, or permission to omit code. The application must
supply truthful receipts, a stable path namespace, and invalidate the
epoch when its retention evidence is no longer known.

Four local tests pass, including 32,802 comparisons of small interval
sets against an independent explicit line-set oracle, mixed identity
refusal, gaps/adjacency and malformed input. The aggregate pilot
runner requires all four tests. No source file or receipt input is
modified.
