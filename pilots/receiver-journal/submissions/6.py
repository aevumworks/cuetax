import json
from pathlib import Path


class JournalError(ValueError):
    pass


def _reject_constant(token):
    raise ValueError(token)


def read_journal(source):
    """Return committed records in file order."""
    records = []
    # Only a physical LF commits a frame. The tail may end mid-UTF-8.
    with Path(source).open("rb") as journal:
        for number, frame in enumerate(journal, 1):
            if not frame.endswith(b"\n"):
                break
            if not frame.strip():
                continue
            try:
                text = frame.decode("utf-8")
                records.append(json.loads(text, parse_constant=_reject_constant))
            except (ValueError, RecursionError) as exc:
                raise JournalError(f"line {number}") from exc
    return records
