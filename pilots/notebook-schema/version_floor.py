"""Audit the complete pinned 2.9–2.34 stable wheel series, without importing it."""
import argparse
import ast
from email import message_from_bytes
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from audit import BASE, fields

VERSIONS = tuple(sorted(
    [f"2.{minor}.0" for minor in range(9, 35)] + ["2.12.1", "2.18.1", "2.30.1"],
    key=lambda v: tuple(map(int, v.split(".")))))


def get_ast(archive, module):
    name = BASE + module + ".py"
    if name not in archive.namelist():
        return None
    info = archive.getinfo(name)
    if info.file_size > 1000000:
        raise ValueError("unexpectedly large declaration")
    return ast.parse(archive.read(info))


def assignments(tree, name):
    return [n.value for n in tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]


def inspect_wheel(path, expected_version):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("unexpectedly large wheel")
    with ZipFile(path) as archive:
        metadata = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        if len(metadata) != 1 or archive.getinfo(metadata[0]).file_size > 1000000:
            raise ValueError("invalid wheel metadata")
        m = message_from_bytes(archive.read(metadata[0]))
        if m["Name"].lower().replace("_", "-") != "google-genai" or m["Version"] != expected_version:
            raise ValueError("wheel metadata mismatch")
        v = fields(archive, "videocontent", "VideoContentParam")
        if v is None:
            raise ValueError("missing VideoContentParam")
        p = fields(archive, "staticmediaprocessing", "StaticMediaProcessingParam")
        linked = False
        if "processing" in v and p is not None:
            vt, mt = get_ast(archive, "videocontent"), get_ast(archive, "mediaprocessing")
            if vt is None or mt is None:
                raise ValueError("missing processing declaration")
            va = assignments(vt, "ProcessingParam")
            ma = assignments(mt, "MediaProcessingParam")
            classes = [n for n in vt.body if isinstance(n, ast.ClassDef) and n.name == "VideoContentParam"]
            ann = [n.annotation for n in classes[0].body if isinstance(n, ast.AnnAssign)
                   and isinstance(n.target, ast.Name) and n.target.id == "processing"]
            linked = (len(va) == len(ma) == len(ann) == 1
                      and any(isinstance(n, ast.Name) and n.id == "MediaProcessingParam" for n in ast.walk(va[0]))
                      and isinstance(ma[0], ast.Name) and ma[0].id == "StaticMediaProcessingParam"
                      and any(isinstance(n, ast.Name) and n.id == "ProcessingParam" for n in ast.walk(ann[0])))
        return {"version": expected_version,
                "wheel_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "direct_fps_declared": "fps" in v,
                "linked_static_fps_declared": linked and "fps" in p}


def summarize(rows):
    if tuple(row["version"] for row in rows) != VERSIONS:
        raise ValueError("incomplete or misordered stable version series")
    supported = [i for i, row in enumerate(rows) if row["linked_static_fps_declared"]]
    first = supported[0] if supported else None
    return {"examined": len(rows),
            "first_linked_static_fps": rows[first]["version"] if first is not None else None,
            "previous_examined": rows[first-1]["version"] if first is not None and first else None,
            "continuous_through_end": first is not None and supported == list(range(first, len(rows))),
            "direct_fps_declared_versions": [row["version"] for row in rows if row["direct_fps_declared"]]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("wheel_directory", type=Path)
    args = p.parse_args()
    rows = [inspect_wheel(args.wheel_directory / f"google_genai-{v}-py3-none-any.whl", v)
            for v in VERSIONS]
    print(json.dumps({"summary": summarize(rows), "wheels": rows}, indent=2))


if __name__ == "__main__":
    main()
