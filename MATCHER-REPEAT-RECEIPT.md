# Repeated assertions should preserve the same case truth

[Vitest #12474](https://github.com/vitest-dev/vitest/issues/12474)
reports state-dependent outcomes when reusing string matchers
with global or sticky regular expressions. The reporter wants
to propose a fix; this is an independent acceptance experiment.

The actual installed @vitest/expect 5.1.2 StringMatching class
was exercised against 60 deterministic sequences: three ordinary
patterns, five flag sets, positive/negative mode, two case orders.
Each sequence contains six case evaluations. The reference is a
fresh native JavaScript RegExp for every individual value, with
explicit negation. 36 sequences disagree, totaling 66 individual
outcomes among 360 calls. All 360 independent fresh matcher
controls agree with the approved truth. Stateless flags match.
We do not claim these are complete Vitest runner, spy, production
application or security tests.

```sh
node matcher_repeat_receipt.mjs matcher-repeat-example.json
node --test matcher_repeat_receipt.test.mjs
```

Supply one approved Boolean truth per unique case ID and the
ordered observed Boolean roster, including repeated evaluations.
The receipt identifies wrong outcomes, missing or unexpected
case IDs, and inconsistent results for the same case. It trusts
the approved truth roster; it does not infer correct regex
semantics from the observed matcher. Exit 0 exact, 1 difference,
2 malformed input. No dependency is needed for the receipt.
The example is a captured ordinary local matcher sequence.

Native replay uses Node 24 and @vitest/expect 5.1.2:
`node matcher_repeat_native.mjs`.
[Observed outcomes](matcher-repeat-observed.json).
