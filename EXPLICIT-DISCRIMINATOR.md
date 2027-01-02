# Explicit discriminator routing when literal inference fails

[Pydantic #14563](https://github.com/pydantic/pydantic/issues/14563)
reports inference failures for nullable Literal, type aliases and reused
RootModel literal fields. This opt-in helper uses callable discriminators
and explicit internal tags instead of changing wire payloads or patching
Pydantic. No arbitrary discriminator inference.

```python
from typing import Annotated
from pydantic import Discriminator, Tag, TypeAdapter
from explicit_discriminator import dispatcher

# A.kind admits "a" or actual null; B.kind admits "b".
adapter = TypeAdapter(Annotated[
    Annotated[A, Tag("left")] | Annotated[B, Tag("right")],
    Discriminator(dispatcher("kind", {"a":"left", None:"left", "b":"right"}))
])
```

An actual null is deliberately different from a missing discriminator.
Unknown values return no branch; selected union members still perform
their own validation. Explicit routes must be independently chosen
to agree with the branches, not derived from untrusted inputs. Only
string/null values, mapping or model field lookup, and literal
RootModel wrappers are supported. This is a runtime adapter and not a
claim of equivalent generated JSON Schema discriminator metadata.

Real Pydantic 2.13.4: all four native inferred union constructions
failed with discriminator-needs-literal. Explicit routing built all
four, validated and serialized nine approved examples without value
changes, and rejected 20 invalid inputs. The cases cover the nullable,
reused alias, TypedDict alias and reused RootModel profiles.
[Captured actual result](explicit-discriminator-observed.json).

```sh
python -S -B -m unittest test_explicit_discriminator
python -m pip install pydantic==2.13.4
python -B explicit_discriminator_native.py
```
