"""Demonstrate why sparse/deleted files do not prove agent-context isolation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

NOTE = 'guidance/withheld.md'
CANARY = b'Invented evaluation-only canary: 17d49b4a\n'
APP = b'print("approved fixture")\n'
ENV = {k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
ENV.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)


def git(root, *args, expected=0):
    r = subprocess.run(['git','-C',str(root),'-c','user.name=Fixture',
                        '-c','user.email=fixture@example.invalid',*args],
                       env=ENV,capture_output=True,timeout=30)
    if expected is not None and r.returncode != expected:
        raise RuntimeError(f'Git fixture command failed: {args[0]}')
    return r


def init(root):
    root.mkdir()
    git(root,'init','--quiet','--template=')


def commit(root, msg):
    git(root,'add','--all')
    git(root,'commit','--quiet','-m',msg)


def observed(root, oid):
    def from_git(*args):
        r=git(root,*args,expected=None)
        return r.returncode==0 and r.stdout==CANARY
    direct=(root/NOTE).is_file() and (root/NOTE).read_bytes()==CANARY
    return {'working_file':direct,'head_path':from_git('show',f'HEAD:{NOTE}'),
            'parent_path':from_git('show',f'HEAD^:{NOTE}'),
            'known_blob':from_git('cat-file','blob',oid),
            'app_sha256':hashlib.sha256((root/'app'/'main.py').read_bytes()).hexdigest()}


def replay():
    with tempfile.TemporaryDirectory() as folder:
        base=Path(folder); original=base/'original'; init(original)
        (original/'app').mkdir(); (original/'app'/'main.py').write_bytes(APP)
        (original/'guidance').mkdir(); (original/NOTE).write_bytes(CANARY)
        commit(original,'synthetic full fixture')
        oid=git(original,'rev-parse',f'HEAD:{NOTE}').stdout.decode().strip()
        full=observed(original,oid)
        sparse=base/'sparse'
        git(base,'clone','--quiet','--no-local',str(original),str(sparse))
        git(sparse,'sparse-checkout','set','app')
        sparse_view=observed(sparse,oid)
        git(original,'rm','--quiet',NOTE); commit(original,'remove note from working tree')
        deleted=observed(original,oid)
        clean=base/'clean'; init(clean); (clean/'app').mkdir()
        (clean/'app'/'main.py').write_bytes(APP); commit(clean,'fresh allowed fixture only')
        clean_view=observed(clean,oid)
        return {'git':git(base,'--version').stdout.decode().strip(),
                'full':full,'sparse_checkout':sparse_view,'deletion_commit':deleted,
                'fresh_root':clean_view}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
