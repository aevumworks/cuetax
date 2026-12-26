"""Native CPython entrypoint and import-context controls in a disposable fixture."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PROBE="cue_entry_probe_fixture_x19"
HELPER="cue_entry_helper_fixture_x19"
FLAGS={
    "default":[],
    "no_site":["-S"],
    "ignore_env":["-E"],
    "safe_path":["-P"],
    "isolated":["-I"],
    "safe_path_no_site":["-P","-S"],
    "ignore_env_no_site":["-E","-S"],
    "isolated_no_site":["-I","-S"],
}


def replay():
    if sys.version_info<(3,11):raise ValueError("requires CPython 3.11+ flag support")
    with TemporaryDirectory(prefix="cue-entry-") as tmp:
        root=Path(tmp)
        app,envroot,elsewhere=(root/name for name in ("app","environment","elsewhere"))
        for directory in (app,envroot,elsewhere):directory.mkdir()
        (app/(HELPER+".py")).write_text('ORIGIN="sibling"\n',encoding="utf-8")
        (envroot/(HELPER+".py")).write_text('ORIGIN="environment"\n',encoding="utf-8")
        # The synthetic site hook declares only a harmless in-memory marker.
        (envroot/"sitecustomize.py").write_text('CUE_FIXTURE_MARKER="synthetic"\n',encoding="utf-8")
        source=f"""import json, sys
try:
    import {HELPER} as helper
    origin=helper.ORIGIN
except ModuleNotFoundError as exc:
    if exc.name != {HELPER!r}: raise
    origin="missing"
site=sys.modules.get("sitecustomize")
print(json.dumps({{"helper":origin,"synthetic_site_hook":getattr(site,"CUE_FIXTURE_MARKER",None)=="synthetic",
                   "safe_path":bool(sys.flags.safe_path),"ignore_environment":bool(sys.flags.ignore_environment),
                   "no_site":bool(sys.flags.no_site),"isolated":bool(sys.flags.isolated)}}))
sys.exit(7 if origin=="missing" else 0)
"""
        path=app/(PROBE+".py");path.write_text(source,encoding="utf-8")
        env={k:v for k,v in os.environ.items() if not k.upper().startswith("PYTHON")}
        env["PYTHONPATH"]=str(envroot)
        results={}
        for mode in ("script","module"):
            results[mode]={}
            for name,flags in FLAGS.items():
                target=[str(path)] if mode=="script" else ["-m",PROBE]
                proc=subprocess.run([sys.executable,"-B",*flags,*target],
                                    cwd=elsewhere if mode=="script" else app,
                                    env=env,capture_output=True,text=True,timeout=10)
                if not proc.stdout:
                    if mode!="module" or proc.returncode!=1 or ("No module named "+PROBE) not in proc.stderr:
                        raise RuntimeError("unexpected fixture startup failure")
                    result={"probe_started":False,"exit":proc.returncode}
                else:
                    record=json.loads(proc.stdout)
                    if proc.returncode not in (0,7):raise RuntimeError("unexpected fixture result")
                    result={"probe_started":True,"exit":proc.returncode,**record}
                results[mode][name]=result
        return {"python":sys.version.split()[0],"cases":results}


if __name__=="__main__": print(json.dumps(replay(),indent=2,sort_keys=True))
