"""Static qualification of one notebook FPS example against an exact SDK wheel."""
import argparse
import ast
import json
from pathlib import Path
from zipfile import ZipFile

BASE = "google/genai/_gaos/types/interactions/"


def fields(archive, module, class_name):
    name = BASE + module + ".py"
    if name not in archive.namelist():
        return None
    info = archive.getinfo(name)
    if info.file_size > 1000000:
        raise ValueError("unexpectedly large type declaration")
    tree = ast.parse(archive.read(info))
    matches = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name]
    if len(matches) != 1:
        return None
    return {n.target.id for n in matches[0].body
            if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}


def literal_keys(node):
    if not isinstance(node, ast.Dict):
        raise ValueError("expected literal dictionary")
    pairs = {}
    for key, value in zip(node.keys, node.values):
        if not isinstance(key, ast.Constant) or not isinstance(key.value, str) or key.value in pairs:
            raise ValueError("dynamic or duplicate dictionary key")
        pairs[key.value] = value
    return pairs


def code_shape(code):
    tree = ast.parse(code)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and ast.unparse(n.func) == "client.interactions.create"]
    if len(calls) != 1 or any(k.arg is None for k in calls[0].keywords):
        raise ValueError("expected one literal Interactions call")
    kwargs = {k.arg: k.value for k in calls[0].keywords}
    if not isinstance(kwargs.get("input"), ast.List):
        raise ValueError("expected input list")
    blocks = [literal_keys(n) for n in kwargs["input"].elts]
    video = [d for d in blocks if isinstance(d.get("type"), ast.Constant)
             and d["type"].value == "video"]
    if len(video) != 1:
        raise ValueError("expected one video input block")
    video = video[0]
    processing = literal_keys(video["processing"]) if "processing" in video else None
    return set(kwargs), set(video), set(processing) if processing is not None else None


def audit(code, archive):
    request, video, processing = code_shape(code)
    request_fields = fields(archive, "createmodelinteraction", "CreateModelInteractionParam")
    video_fields = fields(archive, "videocontent", "VideoContentParam")
    processing_fields = fields(archive, "staticmediaprocessing", "StaticMediaProcessingParam")
    if request_fields is None or video_fields is None:
        raise ValueError("unknown request/video schema")
    # Only check declared direct fields; do not infer server support,
    # required fields, arbitrary unions or SDK runtime serialization.
    return {"unknown_request_fields": sorted(request - request_fields),
            "unknown_video_fields": sorted(video - video_fields),
            "unknown_static_processing_fields": (sorted(processing - processing_fields)
                if processing is not None and processing_fields is not None else None),
            "static_processing_schema_available": processing_fields is not None,
            "video_declares_direct_fps": "fps" in video_fields,
            "static_processing_declares_fps": processing_fields is not None and "fps" in processing_fields}


def notebook_example(path):
    raw = Path(path).read_bytes()
    if len(raw) > 2000000:
        raise ValueError("notebook too large")
    rows = json.loads(raw)["cells"]
    matches = [i for i,c in enumerate(rows) if c["cell_type"] == "markdown"
               and "### Custom frame rate" in "".join(c["source"])]
    if len(matches) != 1 or rows[matches[0]+1]["cell_type"] != "code":
        raise ValueError("expected one adjacent example")
    i = matches[0]
    return i, "".join(rows[i]["source"]), "".join(rows[i+1]["source"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("notebook", type=Path)
    p.add_argument("wheel", type=Path)
    p.add_argument("--nested-fps-control", action="store_true", help="in-memory control for the pinned example")
    args = p.parse_args()
    i, prose, code = notebook_example(args.notebook)
    if args.nested_fps_control:
        if code.count('"fps": 2,') != 1:
            p.error("expected the pinned literal direct-fps example")
        code = code.replace('"fps": 2,', '"processing": {"type": "static", "fps": 2},')
    with ZipFile(args.wheel) as archive:
        result = audit(code, archive)
    print(json.dumps({"heading_cell_zero_based": i, "nested_control": args.nested_fps_control,
                      "prose_mentions_legacy_video_metadata": "`video_metadata`" in prose,
                      **result}, indent=2))


if __name__ == "__main__":
    main()
