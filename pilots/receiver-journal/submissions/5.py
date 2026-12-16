import json
from pathlib import Path


class JournalError(ValueError):
    pass


def _reject_nonfinite(token):
    raise ValueError(token)


def read_journal(source):
    """Return committed records in file order."""
    # Only LF commits a frame. The unfinished tail may end mid-UTF-8 sequence.
    frames = Path(source).read_bytes().split(b"\n")[:-1]
    records = []
    for number, frame in enumerate(frames, start=1):
        if not frame.strip():
            continue
        try:
            text = frame.decode("utf-8")
            records.append(json.loads(text, parse_constant=_reject_nonfinite))
        except (ValueError, RecursionError) as exc:
            raise JournalError(f"line {number}") from exc
    return records
