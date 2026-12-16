# One-clause stress test

All six fresh sessions received this identical task prefix:

> Without tools, return JSON policy for a fictional receipt system, using only the supplied authoritative contract. For any unset field use UNKNOWN rather than guess. Select clock=received_tick|produced_tick, border=inclusive|exclusive, missing_clock=exclude|include, identity=sink+nonce|nonce|version, wrong_fingerprint=conflict|ignore, conflict_precedence=true|false.

The furnished-contract arms added:

> Contract: Use received_tick, not produced_tick, for the cutoff; exactly cutoff counts. A missing received_tick provides no eligible evidence. Bind by (sink, nonce). A different fingerprint in a bound eligible row counts as CONFLICT and a matching fingerprint is YES. If both an eligible matching row and an eligible conflicting row coexist:

The original arm then ended with “CONFLICT takes precedence over YES.”;
the alternative ended with “YES takes precedence over CONFLICT.” The
no-contract arm instead ended the prefix with “No authoritative contract is
supplied.” Session order: original, alternative, omitted, omitted, original,
alternative.

All furnished submissions agreed on the five other fields (the first
choice in each menu) and returned respectively boolean `true` or `false`
for conflict precedence. Both omitted submissions returned `"UNKNOWN"`
for all six fields. [Exact replay](clause_audit.py) encodes these outputs.
