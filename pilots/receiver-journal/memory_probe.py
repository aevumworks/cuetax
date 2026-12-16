"""Exploratory memory diagnostic; not part of the frozen correctness score."""
import importlib.util
import json
from pathlib import Path
import statistics
import tempfile
import tracemalloc

HERE = Path(__file__).resolve().parent
SIZE = 8 * 1024 * 1024
RECORDS = SIZE // 128

def load(path):
    spec = importlib.util.spec_from_file_location("reader_candidate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def measure(module, path, count):
    tracemalloc.start()
    try:
        records = module.read_journal(path)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if len(records) != count or any(value is not None for value in records):
        raise AssertionError("candidate changed correctness")
    return peak

def main():
    with tempfile.TemporaryDirectory() as folder:
        rows = Path(folder) / "committed"
        tail = Path(folder) / "interrupted"
        line = b"null" + b" " * 123 + b"\n"
        assert len(line) == 128
        with rows.open("wb") as file:
            for _ in range(RECORDS):
                file.write(line)
        with tail.open("wb") as file:
            file.write(b"null\n")
            for _ in range(SIZE // 4096):
                file.write(b"a" * 4096)
        report = {}
        for candidate in sorted((HERE / "submissions").glob("*.py")):
            module = load(candidate)
            report[candidate.stem] = {}
            for label, fixture, count in (("committed", rows, RECORDS), ("interrupted_tail", tail, 1)):
                peaks = [measure(module, fixture, count) for _ in range(3)]
                report[candidate.stem][label] = int(statistics.median(peaks))
        print(json.dumps(report, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
