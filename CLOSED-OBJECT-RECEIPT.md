# Closed-object preflight for strict SDK declarations

OpenAI Python [#2740](https://github.com/openai/openai-python/issues/2740)
describes additionalProperties true surviving strict conversion. Two
actual SDK releases, 3.76.1 and 3.77.0 (Pydantic 2.14.4), emit 14
fictional model declarations per release. The public function-tool helper
and the captured responses.parse(background=True) request agree on the
closure receipt in every case. No external API or provider response is used;
the HTTP transport and queued response are local fictional fixtures.

Per release, six declarations do not satisfy the explicit closed-object
contract: four extra-allow models (top, nested reference, array and
union) and two dynamic maps (typed/untyped). The eight extra-ignore
or extra-forbid controls satisfy this declaration-only check. Both SDK
releases expose the same boundary. A closed declaration does not imply
that an extra-ignore local parser preserves unexpected input; see the
existing schema/object handoff work.

The checker visits recognized schema positions including nested definitions
and branches, checks each object for additionalProperties false, verifies
the required-key roster, flags pattern properties and unresolved or
unsupported references. It returns paths, not payload values. It
conservatively checks all definitions (including unused ones).
This is an opt-in closed-object policy, not full JSON Schema validation,
provider admission guarantee, or proof that a dynamic map can be
semantics-preservingly made closed. It intentionally does not rewrite
the declaration to drop legitimate extra fields. Select a different
representation or explicitly revise/approve the declared contract instead.

```sh
python -m pip install openai==3.77.0 pydantic==2.14.4 httpx2==2.18.4
python closed_object_native.py
python -S -B -m unittest test_closed_object_receipt
python closed_object_receipt.py schema.json --sha256 APPROVED_SHA
```
