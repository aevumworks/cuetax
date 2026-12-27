"""Read-only exact pilot-test source receipt for settled local snapshots."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

LIMIT=16*1024*1024
FILE_LIMIT=1024*1024
SCOPE="pilots/**/test_*.py"
MANIFEST=Path(__file__).resolve().with_name("pilot-test-source.json")


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON member")
        out[k]=v
    return out


def valid_path(path):
    if (not isinstance(path,str) or not re.fullmatch(r"pilots/(?:[A-Za-z0-9_.-]+/)+test_[A-Za-z0-9_.-]+\.py",path)
            or any(p in (".","..") for p in PurePosixPath(path).parts)):
        raise ValueError("unsupported approved path")
    return path


def load_manifest(path,expected_sha256=None):
    with Path(path).open("rb") as f:data=f.read(FILE_LIMIT+1)
    if not data or len(data)>FILE_LIMIT:raise ValueError("manifest budget")
    digest=hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None and digest!=expected_sha256:raise ValueError("manifest hash mismatch")
    doc=json.loads(data.decode("utf8"),object_pairs_hook=unique)
    if not isinstance(doc,dict) or set(doc)!={"scope","files"} or doc["scope"]!=SCOPE:
        raise ValueError("manifest scope")
    files=doc["files"]
    if not isinstance(files,list) or not 1<=len(files)<=1024:raise ValueError("manifest inventory budget")
    expected={}
    for row in files:
        if not isinstance(row,dict) or set(row)!={"path","size","sha256"}:
            raise ValueError("manifest row")
        path=valid_path(row["path"])
        if (path in expected or type(row["size"]) is not int or not 0<=row["size"]<=FILE_LIMIT
                or not isinstance(row["sha256"],str) or not re.fullmatch("[0-9a-f]{64}",row["sha256"])):
            raise ValueError("manifest row value")
        expected[path]=row
    if sum(r["size"] for r in expected.values())>LIMIT:raise ValueError("manifest total budget")
    return expected,digest


def ordinary(path):
    def stamp(info):return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
    initial=path.lstat()
    if not stat.S_ISREG(initial.st_mode) or not 0<=initial.st_size<=FILE_LIMIT:
        raise ValueError("ordinary bounded test file required")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        before=os.fstat(f.fileno())
        if stamp(before)!=stamp(initial):raise ValueError("test identity changed")
        raw=f.read(FILE_LIMIT+1)
        if len(raw)!=initial.st_size or stamp(os.fstat(f.fileno()))!=stamp(initial):
            raise ValueError("test changed during read")
    if stamp(path.lstat())!=stamp(initial):raise ValueError("test changed after read")
    return {"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


def inventory(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError("ordinary root required")
    pilots=root/"pilots"
    if pilots.is_symlink() or not pilots.is_dir():raise ValueError("ordinary pilots root required")
    rows={};count=0;total=0
    def onerror(exc):raise exc
    for directory,dirs,files in os.walk(pilots,followlinks=False,onerror=onerror):
        count+=len(dirs)+len(files)
        if count>20000:raise ValueError("directory inventory budget")
        folder=Path(directory)
        if any((folder/d).is_symlink() for d in dirs):raise ValueError("linked pilot directory")
        for name in files:
            if not (name.startswith("test_") and name.endswith(".py")):continue
            relative=valid_path((folder/name).relative_to(root).as_posix())
            if len(rows)>=1024 or relative in rows:raise ValueError("test inventory budget")
            row=ordinary(folder/name);total+=row["size"]
            if total>LIMIT:raise ValueError("test total budget")
            rows[relative]={"path":relative,**row}
    return rows


def review(root,manifest,expected_sha256=None):
    expected,pin=load_manifest(manifest,expected_sha256)
    actual=inventory(root)
    missing=sorted(expected.keys()-actual.keys())
    extra=sorted(actual.keys()-expected.keys())
    changed=sorted(p for p in expected.keys()&actual.keys() if actual[p]!=expected[p])
    return {"matched":not(missing or extra or changed),"manifest_sha256":pin,"approved_files":len(expected),
            "observed_files":len(actual),"missing":missing,"unexpected":extra,"changed":changed}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path)
    p.add_argument("manifest",type=Path);p.add_argument("--require-manifest-sha256")
    a=p.parse_args()
    try:r=review(a.root,a.manifest,a.require_manifest_sha256)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"pilot test source evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
