"""Pinned UTF-8 text budget using explicit UTF-16-unit weights, not a tokenizer."""
import argparse
import codecs
import hashlib
import json
from pathlib import Path

MAX_BYTES=64*1024*1024


def measure(chunks):
    decoder=codecs.getincrementaldecoder("utf8")("strict")
    sha=hashlib.sha256()
    ascii_units=nonascii_units=total=0
    def count(text):
        return (sum(ord(c)<128 for c in text),
                sum(2 if ord(c)>0xffff else 1 for c in text if ord(c)>=128))
    for block in chunks:
        if type(block) is not bytes:raise ValueError("binary chunks required")
        total+=len(block)
        if total>MAX_BYTES:raise ValueError("source byte budget")
        sha.update(block)
        a,b=count(decoder.decode(block,final=False));ascii_units+=a;nonascii_units+=b
    a,b=count(decoder.decode(b"",final=True));ascii_units+=a;nonascii_units+=b
    # ASCII 1/4, non-ASCII UTF-16 code unit 3/2; round once globally.
    quarters=ascii_units+6*nonascii_units
    return {"sha256":sha.hexdigest(),"bytes":total,"ascii_units":ascii_units,
            "nonascii_utf16_units":nonascii_units,"weighted_quarters":quarters,"estimated_tokens_floor":quarters//4}


def review(path,pin,limit,chunk_size=65536):
    if type(limit) is not int or not 0<=limit<=1_000_000_000 or not 1<=chunk_size<=1024*1024:
        raise ValueError("limit/chunk size")
    with path.open("rb") as f:r=measure(iter(lambda:f.read(chunk_size),b""))
    if r["sha256"]!=pin:raise ValueError("approved source digest mismatch")
    return {**r,"limit":limit,"matched":r["estimated_tokens_floor"]<=limit}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path)
    p.add_argument("--require-source-sha256",required=True);p.add_argument("--limit",required=True,type=int)
    p.add_argument("--chunk-size",type=int,default=65536);a=p.parse_args()
    try:r=review(a.source,a.require_source_sha256,a.limit,a.chunk_size)
    except (ValueError,OSError,UnicodeError):p.exit(2,"text-budget evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
