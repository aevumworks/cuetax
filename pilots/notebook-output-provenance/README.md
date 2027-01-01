# Notebook output provenance receipt (development pilot)

A successful notebook export or an unchanged output is not evidence that
the output corresponds to its current inputs. Compare a notebook with a
separately approved dependency plan and receipts recorded by a trusted
runner when individual cells actually completed:

`python -S -B notebook_receipt.py notebook.json plan.json receipts.json`

Exit 0 means all declared code cells match, 1 means missing, changed or upstream-unverified
evidence, and 2 means invalid input. The checker never executes notebook
code. It uses notebook v4 code cell IDs, normalized source strings,
explicit earlier-cell dependency IDs, a caller-supplied context SHA-256,
and canonical parsed JSON output hashes. It does not use execution_count
as proof. Receipts must be captured at real execution, not reconstructed
from the final notebook. The trusted caller is responsible for ensuring
the context digest covers dataset, environment and external inputs, and
for complete dependency declarations. Undeclared state, side effects,
nondeterministic execution, authenticity, numeric JSON lexical identity,
and actual notebook correctness are outside scope.

The `current()` helper is intended for a trusted execution recorder to
obtain a cell's signature only after the cell has actually run under the
declared inputs. Do not stamp every final cell after a partial run.

`IPYTHONDIR=/tmp/ipython-receipt python -B replay.py` reproduces 20 actual
IPython 9.19.1 persistent-shell partial-run controls using invented code.
12 saved outputs differ from the independent clean rerun; 4 additional
same-output cells need revalidation due to changed declared inputs.
12 scenarios are entirely clean. No model, network, or arbitrary notebook
execution. `python -S -B -m unittest -q` runs seven stdlib tests.

For the included deliberately stale example, run:

`python -S -B notebook_receipt.py notebook.json plan.json receipts.json`

Expect exit 1 and two `input_changed` cells. This example is inert.
