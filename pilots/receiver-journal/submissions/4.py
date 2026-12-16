import json
from pathlib import Path


class JournalError(ValueError):
    pass


def _reject_nonfinite(token):
    raise ValueError(token)


def read_journal(source):
    """Return committed records in file order."""
    # Split before decoding: an uncommitted tail can end mid-character.
    lines = Path(source).read_bytes().split(b"\n")
    lines.pop()  # Everything after the last LF, possibly empty.
    records = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            text = line.decode("utf-8")
            records.append(json.loads(text, parse_constant=_reject_nonfinite))
        except (ValueError, RecursionError) as exc:
            raise JournalError(f"line {number}") from exc
    return records
