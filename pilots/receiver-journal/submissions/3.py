import json
from pathlib import Path


class JournalError(ValueError):
    pass


def _reject_constant(token):
    raise ValueError(f"Invalid JSON constant: {token}")


def read_journal(source):
    """Return committed records in file order."""
    frames = Path(source).read_bytes().split(b"\n")
    frames.pop()  # The bytes following the last LF are not committed.
    records = []
    for number, frame in enumerate(frames, 1):
        if not frame.strip():
            continue
        try:
            record = json.loads(frame.decode("utf-8"), parse_constant=_reject_constant)
        except (ValueError, RecursionError) as exc:
            raise JournalError(f"line {number}") from exc
        records.append(record)
    return records
