# Turn an instruction about example directories into a check

A natural-language command can look valid but refer to a package in a
separate Go module. For a documentation audit, first qualify the package
lookup without compiling or executing an example, particularly when the
example would call an external service.

A public example is [OpenAI Go issue #1465](https://github.com/openai/openai-go/issues/1465), reported by another contributor. At pinned SDK commit
`3300ba5d054f6dab3fd856746756fb85c34a3e77`, the root `go.mod` declares
`github.com/openai/openai-go/v4`, while `examples/go.mod` declares
`github.com/openai/openai-go/examples`. The documented root-relative
example-run path crosses that boundary.

Using the official Go 1.27.4 Linux x64 binary (download checksum verified),
we independently ran package lookup with `go list -find`, no compilation
or execution. All three selected paths (`examples/responses`,
`examples/structured-outputs`, `examples/retries`) returned exit 1 from
the root, and exit 0 from their own directory. This is actual package
resolution evidence, not a successful build, dependency installation or
API execution; no duplicate upstream issue is posted.

```sh
python pilots/go-command-scope/audit.py /path/to/trusted/go /path/to/checkout examples/responses examples/structured-outputs examples/retries
```

The checker compares those two stated working-directory policies for
explicit directories (up to 50). It disables workspace auto-discovery,
module downloading, toolchain auto-download, telemetry and VCS stamping;
cache directories are temporary. `-mod=readonly` requests no mod-file
changes. It does not run the code, parse arbitrary instructions, browse
for targets, or prove an example is safe/useful. It is for a stable trusted
checkout and a trusted local Go executable; environment flags are not an
OS sandbox. `directory_only_resolves` means only that the directory lookup
succeeded; examine Go's error manually before attributing a cause. No
stdout from the source or error details are included in the JSON.

The closed local regression creates a root module and a nested module
whose example code would panic if executed. Package lookup succeeds in
the appropriate directory without running either example; an ordinary
same-module directory resolves from both working directories. It also
checks the synthetic source files remain unchanged.

```sh
CUE_GO=/path/to/trusted/go python -m unittest discover -s pilots/go-command-scope -v
```

Tested on Go 1.27.4, Python 3.12.16, Linux. This is a small executable
qualification for documentation, not evidence of an AI agent's task
performance or a novel Go module-resolution rule.
