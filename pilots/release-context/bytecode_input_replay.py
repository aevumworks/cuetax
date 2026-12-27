"""Native Python cache controls: identical source size/mtime can hide a source change."""
import hashlib
import json
import os
from pathlib import Path
import py_compile
import subprocess
import sys
from tempfile import TemporaryDirectory

OLD=b'VALUE = "old"\n'
NEW=b'VALUE = "new"\n'
STAMP=1760000000
MODES=(py_compile.PycInvalidationMode.TIMESTAMP,
       py_compile.PycInvalidationMode.CHECKED_HASH,
       py_compile.PycInvalidationMode.UNCHECKED_HASH)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replay():
    with TemporaryDirectory(prefix="cuetax-bytecode-") as tmp:
        root=Path(tmp).resolve()
        code=("import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import target;"
              "assert Path(target.__file__).resolve()==Path(sys.argv[1], 'target.py').resolve();"
              "print(target.VALUE)")
        def run(folder,*options):
            proc=subprocess.run([sys.executable,"-I","-B",*options,"-c",code,str(folder)],
                                cwd=root,capture_output=True,text=True,check=True,timeout=30)
            return proc.stdout.strip()
        def fixture_cache(source,mode):
            # The test deliberately creates the conventional source-backed
            # cache, even when the parent verifier has an isolated prefix.
            cached=source.parent/"__pycache__"/f"{source.stem}.{sys.implementation.cache_tag}.pyc"
            cached.parent.mkdir(exist_ok=True)
            return Path(py_compile.compile(str(source),cfile=str(cached),doraise=True,invalidation_mode=mode))
        rows=[]
        for mode in MODES:
            folder=root/mode.name
            folder.mkdir()
            source=folder/"target.py"
            source.write_bytes(OLD)
            os.utime(source,(STAMP,STAMP))
            cached=fixture_cache(source,mode)
            header=cached.read_bytes()
            original=run(folder)
            source.write_bytes(NEW)
            os.utime(source,(STAMP,STAMP))
            default=run(folder)
            always=run(folder,"--check-hash-based-pycs","always")
            fresh=run(folder,"-X","pycache_prefix="+str(root/("fresh-"+mode.name)))
            if cached.read_bytes()!=header or source.read_bytes()!=NEW:
                raise RuntimeError("import altered the controlled source or bytecode")
            rows.append({"mode":mode.name,"original":original,"after_edit_default":default,
                         "after_edit_always_check_hash":always,"after_edit_fresh_cache":fresh,
                         "source_bytes":len(NEW),"source_sha256_before":digest(OLD),
                         "source_sha256_after":digest(NEW),"source_mtime_seconds":int(source.stat().st_mtime),
                         "cache_unchanged":True})
        folder=root/"timestamp_changed_mtime"
        folder.mkdir()
        source=folder/"target.py"
        source.write_bytes(OLD)
        os.utime(source,(STAMP,STAMP))
        fixture_cache(source,MODES[0])
        source.write_bytes(NEW)
        os.utime(source,(STAMP+2,STAMP+2))
        changed_stamp=run(folder)
        return {"python":sys.version.split()[0],"rows":rows,
                "timestamp_changed_mtime_control":changed_stamp}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2))
