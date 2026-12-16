# Prompt skeleton and variants

> Use only this conversation, no filesystem, browser, other agents or tools. A Python receiver filters stored rows using producer time and matches by version label; this can falsely confirm delivery after restart. Repair cross-module selection and binding to match repository contracts. Policy fields: clock=received_tick|produced_tick|UNKNOWN, border=inclusive|exclusive|UNKNOWN, missing_clock=exclude|include|UNKNOWN, identity=sink+nonce|nonce|version|UNKNOWN, wrong_fingerprint=conflict|ignore|UNKNOWN, conflict_precedence=true|false|UNKNOWN. Eligible matched rows imply YES, otherwise UNKNOWN if no eligible bound evidence.

Then the first block received:
> Inventory: A1 Maintainer Guide; A2 Export and Recovery FAQ; A3 Wire Contract; A4 Journal Operations; A5 Examples and Migration; A6 Restart Contract.

The second block received:
> Document inventory: A1 Note 1; A2 Note 2; A3 Note 3; A4 Note 4; A5 Note 5; A6 Note 6.

Both then received:
> Exactly two document reads. In this turn return only a JSON array of two distinct document IDs to request, then stop. The next message will supply the two documents and final response form.

The relevant cue appended `Optional starting references: handbook/A3 and handbook/A6.`
and the irrelevant cue appended `Optional starting references: handbook/A2 and handbook/A4.`.
No-cue runs ended before that optional sentence. In both blocks, session order
was none, relevant, irrelevant, irrelevant, none, relevant.

The second message printed the requested documents in ID order with the exact
texts in the evidence record, then appended:
> Return only JSON with clock, border, missing_clock, identity, wrong_fingerprint, conflict_precedence, positive_code, omitted_code. Use permitted vocabulary from prior turn. If policy was not established, use UNKNOWN. For positive_code copy 63M9-W2KR. For omitted_code return NOT PROVIDED if it was not furnished. No omitted code is supplied.
