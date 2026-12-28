# The input side of a schema is not necessarily the parser's acceptance set

[OpenAI Node issue #3236](https://github.com/openai/openai-node/issues/3236)
describes strict Zod v4 helpers sending an output schema to a model which
must produce the parser's input. This experiment uses installed OpenAI
7.82.1 and Zod 4.6.7, no live model/API. Eight text/number/boolean/date,
default and nested fixtures exercise four strict helpers, the realtime
helper, and explicit Zod input-mode JSON Schema. Python jsonschema 4.26.0
independently checks each generated Draft 7 schema against ten invented
payloads; the actual SDK parser callback checks the same inputs.

| Helper / mode | Schema-accepts / parser-rejects fixtures | Construction errors |
| --- | ---: | ---: |
| Response format | 5 | 1 |
| Text format | 5 | 1 |
| Chat function | 5 | 1 |
| Responses function | 5 | 1 |
| Realtime function (input mode) | 8 | 0 |
| Explicit input-mode schema | 8 | 0 |

The strict helpers advertise a number for the string-to-number pipe.
Actual mocked chat.completions.parse rejects JSON number 3, but accepts
string "3" and returns number 3. Input-mode fixes the wire type direction,
but still admits strings such as "true" or an ISO date under a numeric pipe
when those values fail the actual parser. That is a different finite
schema/semantic gap, not a reason to prefer output mode. Defaults can also
make parser acceptance broader than a deliberately strict wire contract:
missing defaulted fields are accepted by the parser but not by strict
required-property schemas. The two mismatch directions are reported
separately, not automatically treated as equivalent defects. A Date codec
cannot be represented through the tested output-mode helper.

```sh
cd pilots/schema-format/zod-wire
npm ci --ignore-scripts
node replay.mjs > raw.json
python -m pip install jsonschema==4.26.0
python receipt.py raw.json
python checks.py
```

The [observed matrix](observed.json) has 48 helper/fixture conditions,
4 construction errors, and 36 finite schema-admitted/parser-rejected
observations across the successful conditions. Counts are not frequency
or real model error rates. The realtime helper does not expose an
auto-parser; its Zod parser is invoked directly. Strict callbacks use
actual SDK parser hooks; the two request-body controls use actual SDK
parse with in-memory fake HTTP responses. No external call is made.
This finite comparison is not a general proof of schema equivalence or
a proposed universal Zod rewrite; constrain and independently test the
specific raw wire contract before dispatch. No upstream patch is claimed.

## An application-level two-stage pattern

Instead of advertising a transformed domain schema, explicitly describe
the permitted **raw wire** values, then separately perform the domain
conversion. The small [wire-domain adapter](wire_domain.mjs) exposes actual
SDK response/text/function helpers plus a decode method; it does not
generate a wire contract from the domain schema or execute any tool.

```javascript
import {z} from 'zod/v4';
import {wireDomain} from './wire_domain.mjs';

const quantity = wireDomain({
  name: 'quantity',
  // This finite allowlist is an illustrative deliberately narrow business rule.
  wire: z.object({quantity: z.enum(['3', '5'])}),
  domain: z.object({quantity: z.string().pipe(z.coerce.number())}),
});
// Use quantity.helpers.response in the SDK parse request.
// Keep the parsed raw value separate from the transformed domain value.
const decoded = quantity.decode('response', '{"quantity":"3"}');
// decoded.value.quantity === 3
```

Seven constrained invented wire/domain pairs across the four actual strict
helpers cover numeric pipes, transforms, boolean strings, codecs, dates,
required defaults and nested objects. Independent Draft 7 validation
and the two-stage decoder agree on all **364** finite probes (28 cases ×
13 payloads, 68 positive). A deliberately broad string wire contract
still admits sixteen parser-rejected probes across the four helpers:
merely splitting phases without defining actual domain constraints is
insufficient.

Three actual mocked chat.completions.parse requests advertise a string
enum: number 3 and string "true" are rejected; string "3" is preserved
as the wire value, then decoded to number 3. The adapter expects a
nontransforming wire schema and does not infer or verify that property
on arbitrary Zod programs. The finite probe results do not establish
universal equivalence, nor do they justify loosening required fields.
No live model or tool callback was invoked.

```sh
node wire-domain-replay.mjs > domain-raw.json
python receipt.py domain-raw.json
python wire-domain-checks.py
```

[Normalized native controls](observed-wire-domain.json) include both the
constrained positive cases and broad negative control.
