# Qualify one declared Python support boundary by executable metadata checks

A README support claim is not a sufficient installation guarantee. An
actual public [Harmony report #170](https://github.com/openai/harmony/issues/170)
identifies the root vs dependency Python version requirement mismatch.
We independently checked the **real published wheels**, rather than
simulated wheel metadata. No wheel code is executed or installed by
this checker; it reads bounded ZIP metadata and uses `packaging`'s
version/requirement specifiers. The original root
[pyproject](https://github.com/openai/harmony/blob/abd677f7ac962629c808197caa1feb9e3e95d2b0/pyproject.toml)
also declares Python >=3.8 and Pydantic >=2.11.7.

```sh
python -m pip install packaging==26.4
python -m pip download --no-deps --only-binary=:all: --dest wheels openai-harmony==0.0.8 pydantic==2.11.7
python pilots/python-floor/check.py wheels/openai_harmony-*.whl wheels/pydantic-*.whl --python 3.8.20
```

Run in a disposable environment with one matching wheel per glob.
The actual Linux x86-64 wheels downloaded from PyPI and verified against
published SHA-256 metadata were:

- [openai-harmony 0.0.8](https://pypi.org/project/openai-harmony/0.0.8/), `cp38-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64`, SHA-256
  `c007d277218a50db8839e599ed78e0fffe5130f614c3f6d93ae257f282071a29`.
- [pydantic 2.11.7](https://pypi.org/project/pydantic/2.11.7/), `py3-none-any`, SHA-256
  `dde5df002701f6de26248661f6835bbe296a47bf73990135c7d07ce741b9623b`.

| Target | Root declares | Selected direct dependency declares | Verdict |
| --- | --- | --- | --- |
| 3.8.20 | >=3.8 | >=3.9 | selected dependency rejects target |
| 3.9.25 | >=3.8 | >=3.9 | metadata compatible |

The following credential-free offline resolver invocation using these
real wheels also rejected Python 3.8.20 at Pydantic's Python requirement:

```sh
python -m pip install --dry-run --ignore-installed --only-binary=:all: --python-version 3.8.20 --no-index --find-links wheels openai-harmony==0.0.8
```

The checker only inspects one explicitly selected, matching direct
unconditional dependency version. A conditional requirement, extras,
URL, nonmatching version, or absent metadata makes the check invalid.
Exit 1 means the root advertises a target this selected dependency
rejects; 0 means pairwise metadata compatibility **or** the root itself
rejects the target (inspect `status`); 2 means unsupported input.
This is not a full dependency resolver, platform ABI audit, proof that
no other dependency version works, or proof of installation/runtime
compatibility on 3.9.25. The collector did not install the wheels. Pin
and verify the selected artifacts independently; do not run arbitrary
wheel code. No upstream edit or duplicate issue was submitted.

```sh
python -m unittest discover -s pilots/python-floor -v
```

Use this narrow check to qualify a machine-enforceable compatibility
claim before reducing duplicated prose. It gives objective feedback on
this contract, not evidence that all documentation should be removed
or that a model uses fewer tokens in practice.
