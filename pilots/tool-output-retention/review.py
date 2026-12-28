"""Review whether retained tool-output references still resolve to approved bytes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

MAX_MANIFEST=2*1024*1024
MAX_FILE=8*1024*1024
MAX_ROWS=1000
SCHEMA="cuetax.tool-output-retention.v1"


def hash_bytes(b):return hashlib.sha256(b).hexdigest()


def parse(b):
    if len(b)>MAX_MANIFEST:raise ValueError("manifest budget")
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    return json.loads(b.decode("utf8"),object_pairs_hook=pairs)


def read_manifest(p):
    with p.open("rb") as f:return f.read(MAX_MANIFEST+1)


def rows(raw,fields):
    obj=parse(raw)
    if (type(obj) is not dict or set(obj)!={"schema","outputs"} or obj["schema"]!=SCHEMA
            or type(obj["outputs"]) is not list or not 1<=len(obj["outputs"])<=MAX_ROWS):
        raise ValueError("manifest schema")
    result={}
    for row in obj["outputs"]:
        if type(row) is not dict or set(row)!={"session","generation","call",*fields}:
            raise ValueError("row schema")
        key=(row["session"],row["generation"],row["call"])
        if (type(key[1]) is not int or not 0<=key[1]<=100_000_000 or
            any(type(x) is not str or not re.fullmatch("[A-Za-z0-9_-]{1,128}",x) for x in (key[0],key[2])) or key in result):
            raise ValueError("invalid/duplicate output identity")
        result[key]=row
    return result


def retained(root,relative):
    if type(relative) is not str or len(relative)>1024:
        raise ValueError("invalid reference")
    parts=relative.split("/")
    if not 1<=len(parts)<=16 or any(not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}",x) or x.endswith(".") for x in parts):
        raise ValueError("unsafe reference")
    if any(x.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))} for x in parts):
        raise ValueError("reserved path component")
    path=root
    for i,x in enumerate(parts):
        path=path/x
        info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0)&0x400:
            raise ValueError("linked reference")
        if i<len(parts)-1 and not stat.S_ISDIR(info.st_mode):raise ValueError("reference parent")
    if not stat.S_ISREG(info.st_mode) or info.st_size>MAX_FILE:raise ValueError("reference extent")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as f:
        before=os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>MAX_FILE:
            raise ValueError("opened reference extent")
        content=f.read(MAX_FILE+1)
        finished=os.fstat(f.fileno())
    after=path.stat()
    key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    # Path and descriptor metadata may use different timestamp representations
    # (notably NTFS after replacing a file's contents). Compare like snapshots;
    # tie the open descriptor to the path by size and available file identity.
    if (key(info)!=key(after) or key(before)!=key(finished)
            or len(content)!=info.st_size or len(content)!=before.st_size
            or (info.st_ino and before.st_ino and (info.st_dev,info.st_ino)!=(before.st_dev,before.st_ino))):
        raise ValueError("changed reference snapshot")
    return len(content),hash_bytes(content)


def review(root,approved,observed,pin):
    if hash_bytes(approved)!=pin:raise ValueError("approved manifest digest")
    a=rows(approved,("bytes","sha256"));b=rows(observed,("path",))
    for row in a.values():
        if (type(row["bytes"]) is not int or not 0<=row["bytes"]<=MAX_FILE or
            type(row["sha256"]) is not str or not re.fullmatch("[0-9a-f]{64}",row["sha256"])):
            raise ValueError("approved extent/hash")
    if (not root.is_dir() or root.is_symlink() or
            getattr(root.lstat(),"st_file_attributes",0)&0x400):
        raise ValueError("settled local root required")
    rejected=[]
    for ordinal,(key,row) in enumerate(a.items()):
        if key not in b:
            rejected.append({"approved_ordinal":ordinal,"reason":"missing_reference"});continue
        try:actual=retained(root,b[key]["path"])
        except FileNotFoundError:
            rejected.append({"approved_ordinal":ordinal,"reason":"missing_file"});continue
        except (OSError,ValueError):
            rejected.append({"approved_ordinal":ordinal,"reason":"unavailable_reference"});continue
        if actual!=(row["bytes"],row["sha256"]):
            rejected.append({"approved_ordinal":ordinal,"reason":"changed_content"})
    extra=len(b.keys()-a.keys())
    return {"matched":not(rejected or extra),"approved_sha256":pin,"observed_sha256":hash_bytes(observed),
            "approved_outputs":len(a),"observed_outputs":len(b),"unexpected_outputs":extra,"rejected":rejected}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=review(a.root,read_manifest(a.approved),read_manifest(a.observed),a.require_approved_sha256)
    except (ValueError,OSError,TypeError,RecursionError):p.exit(2,"tool-output retention evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
