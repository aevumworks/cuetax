"""Replay two fixed install-extra spellings through a harmless argv stub."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

SHELLS = {"bash": ["--noprofile", "--norc"], "zsh": ["-f"]}
EXPECTED = ["install", "openai[aiohttp]"]
# Only these fixed snippets are executed, never extracted Markdown.
SNIPPETS = {
    "bare": "pip() { printf '%s\\n' \"$@\"; }\npip install openai[aiohttp]\n",
    "quoted": "pip() { printf '%s\\n' \"$@\"; }\npip install 'openai[aiohttp]'\n",
}


def replay():
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for shell, flags in SHELLS.items():
            executable = shutil.which(shell, path=os.defpath)
            if not executable:
                raise RuntimeError(f"{shell} is required for this fixed replay")
            for populated in (False, True):
                with tempfile.TemporaryDirectory(dir=tmp) as directory:
                    if populated:
                        Path(directory, "openaia").touch()
                    env = {"PATH": os.defpath, "LANG": "C", "HOME": directory}
                    for name, script in SNIPPETS.items():
                        common = dict(cwd=directory, env=env, text=True,
                                      capture_output=True, timeout=5)
                        prefix = [executable, *flags]
                        syntax = subprocess.run([*prefix, "-n"], input=script, **common)
                        actual = subprocess.run([*prefix, "-c", script], **common)
                        argv = actual.stdout.splitlines()
                        rows.append({
                            "shell": shell, "matching_filename": populated,
                            "spelling": name, "syntax_exit": syntax.returncode,
                            "stub_exit": actual.returncode, "argv": argv,
                            "exact": actual.returncode == 0 and argv == EXPECTED,
                        })
    return rows


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
