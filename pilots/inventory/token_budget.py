"""Measure a declared literal text assembly with explicit offline tokenizer vocabularies."""
import argparse
import json
from pathlib import Path

from check import read_selected

ENCODINGS=("cl100k_base","o200k_base")
SEPARATOR="\n\n"


def audit(files):
    import tiktoken
    texts=[(name,data.decode("utf-8",errors="strict")) for name,data in files.items()]
    if sum(len(data) for data in files.values())>4*1024*1024:
        raise ValueError("aggregate scope exceeds 4 MiB")
    results=[]
    for name in ENCODINGS:
        encoding=tiktoken.get_encoding(name)
        def count(text):
            return len(encoding.encode_ordinary(text))
        separate=[{"path":path,"utf8_bytes":len(files[path]),"tokens":count(text)}
                  for path,text in texts]
        joined=SEPARATOR.join(text for _,text in texts)
        naive=sum(r["tokens"] for r in separate)+(len(texts)-1)*count(SEPARATOR)
        actual=count(joined)
        equal_size=[{"utf8_bytes":len(text.encode("utf-8")),"tokens":count(text)}
                    for text in ("hello world!","建筑图纸")]
        boundary=[{"separate":sum(count(x) for x in fragments),"joined":count("".join(fragments))}
                  for fragments in (("hel","lo"),("建","筑"),("hello"," world"))]
        results.append({"encoding":name,"files":separate,"sum_file_tokens":sum(r["tokens"] for r in separate),
                        "sum_files_and_separators":naive,"assembled_tokens":actual,
                        "separate_minus_assembled":naive-actual,"equal_12_byte_control":equal_size,
                        "raw_boundary_controls":boundary})
    return {"tiktoken":tiktoken.__version__,"separator":"two_lf","scope_files":len(files),
            "source_bytes":sum(len(v) for v in files.values()),"results":results}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("scope",type=Path)
    a=p.parse_args()
    try:
        if a.scope.stat().st_size>1024*1024:
            raise ValueError("scope exceeds 1 MiB")
        scope=json.loads(a.scope.read_text(encoding="utf-8"))
        if not isinstance(scope,list) or not 1<=len(scope)<=16:
            raise ValueError("expected 1 to 16 selected files")
        report=audit(read_selected(a.root,scope))
    except (OSError,ValueError,TypeError,ImportError,RecursionError) as exc:
        p.exit(2,"token budget unavailable: "+str(type(exc).__name__)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=True))


if __name__=="__main__":
    main()
