import json
from pathlib import Path


class JournalError(ValueError):
    pass


def read_journal(source):
    """Return committed records in file order."""
    text = Path(source).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]
