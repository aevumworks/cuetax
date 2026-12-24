# An executable qualification for a documentation instruction

"Keep commands copyable" is useful guidance, but a prose instruction
alone cannot verify shell syntax. This small independent qualification
uses an existing CommonMark parser and the local shell's **syntax-only**
mode. It does not run any command in the Markdown and is not a new shell
lint engine.

```sh
python -m pip install markdown-it-py==3.0.0
python pilots/shell-fences/check.py README.md --expect-blocks 3
python -m unittest discover -s pilots/shell-fences -v
```

For the first command example above, Python dependencies are required;
the second command's input and expected count must be chosen for the
document actually being checked. Run in a POSIX environment with
`/bin/sh` and `/bin/bash`. The count is declared in advance; if the
selected block count differs, the tool reports coverage mismatch rather
than claiming success by checking nothing. Only fences with exact labels
`sh` and `bash` are selected, and the corresponding shell parses them
with `-n`, a minimal environment and no Bash startup profiles. Outputs
contain block locations and statuses, not source code. Exit 0 means all
declared blocks parse, 1 means a syntax rejection, 2 means missing
coverage or an unavailable check.

This is deliberately weaker than a working-command check. The tests
show a syntactically valid command with a nonexistent executable passes;
a harmless file-writing command is never executed. It does not identify
shell commands in prose, verify dependencies or command behavior,
validate shell transcripts, or protect against arbitrary changes to
the intended documentation. Use established tools such as
[ShellCheck](https://github.com/koalaman/shellcheck) or
[shfmt](https://github.com/mvdan/sh) for richer shell analysis.

## Real upstream documentation control

A prior merged [RSIGames-Play PR #33](https://github.com/Coolnextai/RSIGames-Play/pull/33)
removed duplicated Markdown prose from the English test commands.
On the later upstream snapshot
[`4f9f78e`](https://github.com/Coolnextai/RSIGames-Play/tree/4f9f78eb2dea85fbed13e895841d8392124c0e41)
the equivalent Chinese block still failed syntax checking. We used the
actual public Markdown files at this revision and a
[one-line candidate deletion](https://github.com/aevumworks/RSIGames-Play/commit/a4efb3d7b25d8788fae0080160d1cac675cf39ce)
in the fork; the original explanation and links remain elsewhere.

| Checked document | Declared shell fences | Accepted | Rejected |
| --- | ---: | ---: | ---: |
| English upstream | 3 | 3 | 0 |
| Chinese upstream | 3 | 2 | 1 |
| Chinese one-line candidate | 3 | 3 | 0 |

The rejected fence starts at line 219; the legacy direct extraction of
that same test-command fence also failed both bash/sh syntax before
the change and passes after. No upstream PR was created because the
integration refused it; the candidate stays in the fork.

This supplies one example of an objective check replacing a narrow
part of a prose instruction; no model sessions or instruction
ablation runs were conducted, and no claim is made about retention or
deletion of the broader documentation.

## A syntax pass can still lose an argument

[OpenAI Python SDK issue #4457](https://github.com/openai/openai-python/issues/4457)
reports an unquoted package extra. The public README blob
`aa8bce77bede99b6cf238d8574de7d66de0baed5` contains
`pip install openai[aiohttp]`. A fixed local replay uses a shell function
named `pip` that only prints its arguments. No package installation,
network request, upstream shell script or arbitrary Markdown is executed.

| Shell and temporary directory | Bare extra | Single-quoted extra |
| --- | --- | --- |
| Bash 5.2.37, empty | Exact | Exact |
| Bash 5.2.37, contains `openaia` | Wrong argument | Exact |
| Zsh 5.9, empty | No match, exit 1 | Exact |
| Zsh 5.9, contains `openaia` | Wrong argument | Exact |

All eight scripts pass their shell's syntax-only check. Three of the four
bare cases fail exact argument delivery; all four quoted cases pass. The
matching filename is a deliberately controlled fixture, not an assertion
about any user's directories.

Run the fixed replay with both shells installed:
```sh
python pilots/shell-fences/extra_replay.py
```

This illustrates why a narrowly specified argument contract can supplement
syntax checking. It is not a generic command executor or an evaluation of
arbitrary shell snippets. The upstream issue already exists; no duplicate
contribution was submitted.
