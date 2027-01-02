# Equal model schemas do not establish retained object identity

Model factories may specialize one generic class in stages or directly.
[Pydantic #14699](https://github.com/pydantic/pydantic/issues/14699) describes
equivalent final arguments that can produce separate Python classes.
That matters in-process when a tool result is passed between consumers
which expect the exact same declared model class.

We tested actual Pydantic 2.13.4 and 2.14.4 on Python 3.12, using fresh
generic origins for each construction ordering. Five direct/staged
pairings × two orders × two releases = 20 observations. All 20 compared
JSON schemas and payload dumps are equal. In both releases, the two
parameter Pair, the collapsed None union and nested list None cases
each produce two different classes in both orders: 12 of 20 objects
are copied by validation instead of retained. The list[int] and optional
controls retain identity on this runtime (the reported optional behavior
on Python 3.15 was not reproduced). No claim about all Python versions
or general validation equivalence.

A small process-local registry makes intended sharing explicit: trusted
producer and consumer retrieve the same retained class by a unique
declaration ID. The declaration uses one directly supplied final
argument tuple. It refuses duplicate declaration IDs, unresolved
type variables, implicit None and forward references. Exact class
identity is checked before handing an existing instance to consumers,
rather than inferring identity from schema equality or coercing objects.

```python
from generic_identity import GenericIdentityRegistry
registry = GenericIdentityRegistry()
# Page is the application's trusted generic model origin.
PageOfInt = registry.declare("page-int", Page, (int,))
ProducerPage = registry.resolve("page-int")
existing = ProducerPage(value=3)
assert registry.require_instance("page-int", existing) is existing
```

The native controls explicitly declare a shared class and use it on
both sides; all 20 registered holder validations retain the object.
This is a narrow process-local application convention. It does not
change Pydantic's cache, equate arbitrary types, canonicalize unions,
auto-convert foreign instances or establish cross-process identity.
Only trusted final ordinary types and builtin alias/union expressions
are accepted; use NoneType explicitly. Distinct logical declarations
stay distinct registry keys, even if native classes happen to coincide.
No upstream patch or performance claim.

```sh
python -m pip install pydantic==2.14.4
python -B generic_identity_native.py
python -B -m unittest generic_identity_checks
```
