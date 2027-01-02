from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_STORED
import argparse

def build(path):
    directory=Path(__file__).resolve().parent
    entries={k:(directory/k).read_bytes() for k in ("strict_map_cli.py","closed_integer_map.py","closed_object_receipt.py")}
    entries["__main__.py"]=b"from strict_map_cli import main\nraise SystemExit(main())\n"
    with Path(path).open("xb") as f,ZipFile(f,"w") as z:
        for name,raw in sorted(entries.items()):
            i=ZipInfo(name,date_time=(1980,1,1,0,0,0));i.compress_type=ZIP_STORED;i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,raw)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output");build(p.parse_args().output)
