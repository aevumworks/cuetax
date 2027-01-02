"""Check a source-pinned HandoffCut adapter at the actual SDK mock request boundary."""
import argparse
import asyncio
import hashlib
import importlib.util
import json
import logging
from pathlib import Path
import replay

# Pin independently against the published HandoffCut commit.
ADAPTER_SHA256 = "7f6d4cba3842901b434ed3a1c39bb0b58cef180306ffcb84e3880e2db7b5a976"


def load(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ADAPTER_SHA256:
        raise ValueError("unexpected HandoffCut adapter source")
    # Execute only the explicitly pinned, reviewed local source.
    spec=importlib.util.spec_from_loader("pinned_boundary_adapter",loader=None)
    module=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module.adapt


async def run(adapter):
    original=replay.inputs
    def inputs(case,typed):
        return adapter(original(case,False))
    # Replace the harness input builder, never the SDK transformer or transport.
    replay.inputs=inputs
    try:
        results=[]
        for case in replay.CASES:
            for afc in (False,True):
                for stream in (False,True):
                    for asynchronous in (False,True):
                        result=await replay.replay(case,False,stream,asynchronous,afc)
                        first=result["first_receipt"]["matched"]
                        final=result["continuation_receipt"]["matched"] if afc else None
                        if not first or (afc and not final):
                            raise ValueError("approved context mismatch at mock request boundary")
                        results.append({"case":case,"afc":afc,"stream":stream,"async":asynchronous,
                                        "first_matches":first,"continuation_matches":final})
        return {"version":replay.genai.__version__,"invocations":len(results),
                "mock_requests":sum(2 if r["afc"] else 1 for r in results),"rows":results}
    finally:
        replay.inputs=original


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("adapter")
    args=p.parse_args()
    logging.getLogger("google_genai").setLevel(logging.ERROR)
    print(json.dumps(asyncio.run(run(load(args.adapter))),sort_keys=True))
