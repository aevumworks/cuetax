"""Pinned own release only: source-checkout versus installed-command contract."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv
from zipfile import ZipFile

WHEEL_SHA='da36385ae763adaf2b322ceb2dd375ff89c2656108fad8aa70a8ea0d7d949205'
SOURCE_SHA='0731fe9614ee8b53ff3c62626acb37816c7fe0986f682ac455e34247469b3dba'
PREFIX='batchreceipt-0.1.0-beta.2/'
FILES=('batchreceipt.py','fixture.py','example.json')


def verify(path,digest):
    if path.stat().st_size>1024*1024 or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('expected the exact pinned BatchReceipt beta.2 artifact')


def replay(wheel,source):
    wheel,source=wheel.resolve(),source.resolve()
    verify(wheel,WHEEL_SHA);verify(source,SOURCE_SHA)
    with TemporaryDirectory() as td:
        root=Path(td);checkout=root/'source';installed=root/'installed';checkout.mkdir();installed.mkdir()
        with ZipFile(source) as archive:
            # Exact known member names only, no general archive extraction.
            for name in FILES:(checkout/name).write_bytes(archive.read(PREFIX+name))
        with ZipFile(wheel) as archive:
            inventory={name:name in archive.namelist() for name in FILES}
        env=venv.EnvBuilder(with_pip=True);env.create(root/'venv')
        scripts=root/'venv'/('Scripts' if sys.platform=='win32' else 'bin')
        py=scripts/('python.exe' if sys.platform=='win32' else 'python')
        cli=scripts/('batchreceipt.exe' if sys.platform=='win32' else 'batchreceipt')
        def run(args,cwd):
            return subprocess.run([str(a) for a in args],cwd=cwd,capture_output=True,text=True,timeout=60)
        install=run([py,'-I','-m','pip','install','--no-index','--no-deps',wheel],installed)
        if install.returncode:raise RuntimeError('offline wheel install failed')
        direct=[py,'batchreceipt.py','--contract','example.json','--stage','demo-out','--',py,'fixture.py','{out}','partial']
        from_source=run(direct,checkout)
        src_result=json.loads(from_source.stdout)
        if (from_source.returncode!=1 or src_result['producer_exit']!=0 or src_result['retry_candidates']!=['b']
                or not (checkout/'demo-out/a.json').is_file()):
            raise RuntimeError('source demo contract differs')
        from_installed=run(direct,installed)
        if from_installed.returncode!=2 or (installed/'demo-out').exists():
            raise RuntimeError('installed-context negative control differs')
        demo=run([cli,'--demo'],installed)
        installed_report=json.loads(demo.stdout)
        if demo.returncode!=0 or not installed_report['demo_ok']:
            raise RuntimeError('installed demo contract differs')
        module=run([py,'-I','-c','import batchreceipt;print(batchreceipt.__file__)'],installed)
        if module.returncode!=0 or (root/'venv') not in Path(module.stdout.strip()).resolve().parents:
            raise RuntimeError('installed module origin not verified')
        return {'wheel_inventory':inventory,'source_demo':{'exit':from_source.returncode,'producer_exit':src_result['producer_exit'],'retry_candidates':src_result['retry_candidates']},
                'source_command_in_installed_context':{'exit':from_installed.returncode,'stage_created':False},
                'installed_console_demo':{'exit':demo.returncode,'demo_ok':installed_report['demo_ok']},
                'module_origin_verified_in_venv':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('wheel',type=Path);p.add_argument('source',type=Path);args=p.parse_args()
    print(json.dumps(replay(args.wheel,args.source),indent=2))
