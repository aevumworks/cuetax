"""Qualify explicitly listed Go package paths without building or running examples."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from tempfile import TemporaryDirectory


def audit(go, root, examples):
    go=Path(go).resolve(strict=True)
    root=Path(root).resolve(strict=True)
    if not root.is_dir() or not (root/'go.mod').is_file():
        raise ValueError('expected trusted Go module root')
    if not 1<=len(examples)<=50 or len(set(examples))!=len(examples):
        raise ValueError('provide 1–50 unique explicit directories')
    for name in examples:
        path=PurePosixPath(name)
        if (name!=path.as_posix() or path.is_absolute() or any(not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',p) for p in path.parts) or not path.parts):
            raise ValueError('use canonical relative directory names')
        current=root
        for part in path.parts:
            current=current/part
            if current.is_symlink() or not current.is_dir():
                raise ValueError('selected directory unavailable')
    with TemporaryDirectory(prefix='cue-go-scope-') as temp:
        t=Path(temp)
        env={k:os.environ[k] for k in ('PATH','SystemRoot','WINDIR') if k in os.environ}
        env.update(HOME=str(t),USERPROFILE=str(t),TMPDIR=str(t),TEMP=str(t),TMP=str(t),
                   GOENV='off',GOWORK='off',GOTOOLCHAIN='local',GOPROXY='off',GONOPROXY='none',
                   GOVCS='*:off',GOTELEMETRY='off',GOPATH=str(t/'gopath'),GOCACHE=str(t/'cache'),
                   GOMODCACHE=str(t/'modules'))
        def invoke(args,cwd):
            return subprocess.run([str(go),*args],cwd=cwd,env=env,capture_output=True,text=True,timeout=30)
        ver=invoke(['version'],root)
        if ver.returncode or not ver.stdout.startswith('go version go'):
            raise ValueError('expected a trusted actual Go toolchain')
        rows=[]
        for name in examples:
            here=invoke(['list','-find','-mod=readonly','-buildvcs=false','./'+name],root)
            there=invoke(['list','-find','-mod=readonly','-buildvcs=false','.'],root/name)
            rows.append({'path':name,'root_exit':here.returncode,'directory_exit':there.returncode,
                         'classification': 'both_resolve' if here.returncode==there.returncode==0 else
                          ('directory_only_resolves' if here.returncode!=0 and there.returncode==0 else 'needs_review')})
    return {'toolchain':ver.stdout.strip(),'observations':rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('go',type=Path,help='trusted Go executable path')
    p.add_argument('root',type=Path,help='stable trusted checkout')
    p.add_argument('examples',nargs='+')
    a=p.parse_args()
    try:
        print(json.dumps(audit(a.go,a.root,a.examples),indent=2))
    except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
        p.error(f'qualification unavailable: {type(exc).__name__}')


if __name__=='__main__':
    main()
