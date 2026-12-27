# Format declaration is not evidence of format validation

[Draft 2020-12](https://json-schema.org/draft/2020-12/json-schema-validation)
separates annotation and assertion behavior. The
[jsonschema library documentation](https://python-jsonschema.readthedocs.io/en/v4.26.0/validate/)
also describes optional format-checker dependencies.

This optional local receipt checks the installed **jsonschema 4.26.0**
Draft202012 validator twice (default, then its native format checker),
reports declarations that have no registered checker, and traces actual
checker calls, string calls and caught format failures by name.

```sh
python -m pip install jsonschema==4.26.0
python -B pilots/schema-format/format_receipt.py schema.json instance.json --require-known-formats
```

Exit 0 means the checker-enabled validator accepts the instance (and all
declared format names are registered if the explicit gate is selected);
1 means rejected or unregistered name under that gate; 2 means the review
is unavailable. A registered format checker is not proof of a valid input,
a complete semantic check, or an exercised schema location. A format
failure inside a rejected anyOf branch may coexist with a valid instance.
An optional missing property can have zero calls; a format applied to a
nonstring can be a no-op. Repeated format names aggregate at name level,
not per declaration, and a checker call is not a claim of an assertion
affecting the ultimate result.

For safety this pilot accepts only trusted bounded UTF-8 JSON files
(1 MiB each, duplicate members and nonfinite constants rejected),
an explicit local subset of Draft 2020-12 schema keywords (depth 32,
10,000 schema nodes). References, custom vocabularies, regex patterns
and unknown schema keywords are unavailable; no schema retrieval, API
inference, or arbitrary remote resource access occurs. The output
contains counts and declared format names, not instance values.

## Native replay (two environments, same library)

```sh
python -B pilots/schema-format/replay.py base
python -m pip install rfc3339-validator==0.1.4 six==1.17.0
python -B pilots/schema-format/replay.py date-extra
```

Run the first command in a clean environment having only the core
jsonschema dependencies, then add the pinned date validator. The
[core result](observed-core.json) and [date-extra result](observed-date-extra.json)
record nine invented cases in each environment. With the same jsonschema
version the malformed date-time initially passes the checker-enabled
validation (no checker registered); after adding the one date dependency,
it fails. Invalid UUID fails in both checker-enabled runs but passes default
validation. The invented format and URI without a registered checker pass;
optional absent field has no calls; nonstring UUID and a fallback anyOf
branch show why registered or called does not imply effective rejection.
The native replay also verifies CLI fail-closed behavior for unknown
format registration, duplicate schema member and private-value omission.
This is an observational qualification tool, not a jsonschema defect claim.
