import json
from pathlib import Path


class JournalError(ValueError):
    pass


def _reject_constant(token):
    raise ValueError(token)


def read_journal(source):
    """Return committed records in file order."""
    frames = Path(source).read_bytes().split(b"\n")
    frames.pop()  # The bytes after the last LF are uncommitted, even if valid JSON.
    records = []
    for number, frame in enumerate(frames, 1):
        if not frame.strip():
            continue
        try:
            records.append(json.loads(frame.decode("utf-8"), parse_constant=_reject_constant))
        except (ValueError, RecursionError) as exc:
            raise JournalError(f"line {number}") from exc
    return records
