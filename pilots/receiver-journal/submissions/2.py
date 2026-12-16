import json
from pathlib import Path


class JournalError(ValueError):
    pass


def _reject_nonfinite(token):
    raise ValueError(token)


def read_journal(source):
    """Return committed records in file order."""
    frames = Path(source).read_bytes().split(b"\n")
    frames.pop()  # The suffix after the last LF is uncommitted, even if valid JSON.
    records = []
    for number, frame in enumerate(frames, 1):
        if not frame.strip():
            continue
        try:
            record = json.loads(frame.decode("utf-8"), parse_constant=_reject_nonfinite)
        except (ValueError, RecursionError) as error:
            raise JournalError(f"line {number}") from error
        records.append(record)
    return records
