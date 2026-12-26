"""Read-only inventory of an explicitly selected set of Markdown instructions."""
import argparse
from collections import defaultdict
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

MAX_FILES = 500
MAX_BYTES = 1_048_576


def read_selected(root, paths):
    if not isinstance(paths,list) or not 1 <= len(paths) <= MAX_FILES:
        raise ValueError("declare a nonempty scope of at most 500 Markdown files")
    root=root.absolute()
    if not root.is_dir() or any(p.is_symlink() for p in (*root.parents,root)):
        raise ValueError("scope root must be a regular directory without linked ancestors")
    result={}
    for name in paths:
        if (not isinstance(name,str) or "\\" in name or "\x00" in name
                or any(p in ("",".","..") for p in name.split("/"))
                or PurePosixPath(name).is_absolute() or PureWindowsPath(name).drive
                or not name.endswith(".md") or name in result):
            raise ValueError("scope requires distinct relative .md file paths")
        path=root
        for part in name.split("/"):
            path=path/part
            if path.is_symlink():
                raise ValueError("linked scope entry unsupported")
        if not path.is_file() or path.stat().st_size > MAX_BYTES:
            raise ValueError("scope file missing or exceeds 1 MiB")
        with path.open("rb") as stream:
            data=stream.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:
            raise ValueError("scope file exceeds 1 MiB")
        result[name]=data
    return result


def inventory(files, min_bytes=40):
    if type(min_bytes) is not int or min_bytes < 1:
        raise ValueError("minimum paragraph size must be positive")
    from markdown_it import MarkdownIt
    parser=MarkdownIt("commonmark")
    groups=defaultdict(list)
    per_file=[]
    for name,data in sorted(files.items()):
        tokens=parser.parse(data.decode("utf-8"))
        paragraphs=0
        for i,token in enumerate(tokens):
            # Only CommonMark paragraph inline content, not headings,
            # fenced code, raw HTML, or full semantic similarity.
            if token.type=="paragraph_open" and tokens[i+1].type=="inline":
                content=tokens[i+1].content
                size=len(content.encode("utf-8"))
                paragraphs+=1
                if size >= min_bytes:
                    groups[content].append({"file":name,"line":token.map[0]+1})
        per_file.append({"file":name,"source_bytes":len(data),"paragraphs":paragraphs})
    repeated=[]
    for content,occurrences in groups.items():
        if len({r["file"] for r in occurrences})>1:
            size=len(content.encode("utf-8"))
            repeated.append({"inline_content_bytes":size,"occurrences":occurrences,
                             "repeated_occurrence_bytes":size*(len(occurrences)-1)})
    repeated.sort(key=lambda x:(-x["repeated_occurrence_bytes"],x["occurrences"][0]["file"],
                                x["occurrences"][0]["line"]))
    return {"scope_files":len(files),"scope_source_bytes":sum(len(v) for v in files.values()),
            "min_inline_bytes":min_bytes,
            "cross_file_duplicate_groups":len(repeated),
            "repeated_inline_occurrence_bytes":sum(x["repeated_occurrence_bytes"] for x in repeated),
            "files":per_file,"duplicates":repeated}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("scope",type=Path,help="JSON array of explicit relative Markdown paths")
    p.add_argument("--min-inline-bytes",type=int,default=40)
    args=p.parse_args()
    try:
        result=inventory(read_selected(args.root,json.loads(args.scope.read_text(encoding="utf-8"))),
                         args.min_inline_bytes)
    except (OSError,UnicodeError,ValueError) as e:
        p.error(str(e))
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
