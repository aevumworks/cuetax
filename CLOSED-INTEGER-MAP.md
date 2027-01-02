# Explicit closed-record representation of an integer map

When a strict object declaration cannot express arbitrary property names,
do not silently set additionalProperties false and lose the map semantics.
For an independently approved string-to-signed-64-bit integer map, this
opt-in representation uses a closed object with an array of closed
records: key string and canonical decimal string. Reversible encoding
keeps every nonempty string key (no Unicode normalization) and exact
integer value. Decoding rejects malformed values, duplicate entry keys,
duplicate JSON members in the raw output, overflow and unwanted fields.

Native OpenAI SDK 3.76.1 and 3.77.0 / Pydantic 2.14.4 use a fictional
local mock transport; tool schemas and caused wire declarations satisfy
the [closed-object preflight](CLOSED-OBJECT-RECEIPT.md). Each version
runs nine actual SDK calls: three valid maps including Unicode and
64-bit boundary values, six invalid records. Four invalid cases passed
the structural parser but were independently refused (duplicate entry,
noncanonical decimal, overflow, duplicate JSON member). The remaining
two failed structural validation. All three accepted maps reconstruct
the original map exactly. No provider calls, real credential, or
provider compatibility guarantee.

```python
from closed_integer_map import encode,decode_json
wire = encode({"编号": 9007199254740993})
# Validate the actual returned JSON before treating it as a map.
assert decode_json('{"entries":[{"key":"编号","decimal":"9007199254740993"}]}') == {"编号":9007199254740993}
```

Use this only when the new representation is explicitly agreed by
sender and receiver. Map ordering is not a semantic requirement;
keys are sorted during encoding. This is not automatic arbitrary
schema translation or model-output correctness.

```sh
python -S -B -m unittest test_closed_integer_map
python closed_integer_map_native.py
```
