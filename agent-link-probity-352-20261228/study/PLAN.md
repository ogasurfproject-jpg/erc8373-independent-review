# Independent Agent Link comparison plan

Prepared on 28 December 2026 UTC for [Probity Open Evidence Lab 352](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8136220489) by Pavlo Tvardovskyi with AI assistance. This is a local, disclosed-answer comparison. The operator has seen the published policy, expected counts, negative controls and capture descriptions. The original reader, capture and scoring implementations and retained run contents will be consulted only after saving the new readings. No external timestamp service is involved.

## Fixed inputs

- [Comparison policy](https://github.com/hdxdfff/agent-link-community/tree/d67e0a9860a0620ffcb4191c1303a0fbedb2fabd/first52/lab/request) and input inventory at `d67e0a9860a0620ffcb4191c1303a0fbedb2fabd`.
- [Published portable rules](https://github.com/hdxdfff/agent-link-community/blob/71befdbfdb1c7f70abd25f85358c12a7ad8d9518/first52/REQUEST.md#portable-comparison-rules) and the three synthetic JSON exports at `71befdbfdb1c7f70abd25f85358c12a7ad8d9518`. The request code comes from the separately pinned public sample, never from a receipt chosen as its own authority.
- [Release 1.3.0](https://github.com/hdxdfff/agent-link-community/releases/tag/first-link-mcp-v1.3.0) at `baff335f3bf9e0acd171d5127758b9fa666c004d`, 71,127 bytes. ZIP SHA-256 `b4bf5dd32da914ccc5ed2dded42aac41ae01b868414f7762a8eadadb502604a8`.
- Only synthetic inputs. No live relay, private export, signing, decryption, service call, configuration change or permissions check against a real account.

## Prior expectations

The study unit is one request with three alternative histories. S, A and D denote a stop acknowledgement, acceptance and dispute. X denotes the published changed acknowledgement control. Test every one- and two-file arrangement of S, A and D, repeat those 12 with the wrong sample code, then test X alone, XX and both orientations of each X plus an intact file. That gives 32 trials per independent implementation. Only the trials in the author's original matrix count toward comparison with their denominators.

| Histories | Expected unique signed payloads | Policy |
|---|---:|---|
| S or SS | 3 | provider_saw_stop |
| A or AA | 5 | caller_accepted |
| D or DD | 5 | caller_disputed |
| SA, AS, SD, DS | 7 | conflict, review_required |
| AD or DA | 6 | conflict, review_required |
| Wrong code or X anywhere | No verdict | Reject the entire comparison |

Verify every occurrence using standard Ed25519 libraries before deduplicating by message reference. Check audience, role, field shapes, request code, direct references and historical times. Compare both file orders including their full evidence sets. A conflict must preserve verified signatures while declining one verified outcome. Authorization remains none, inference unchecked, execution and billing unknown.

Use the portable rules and concrete shapes of these public samples. Where the portable text omits exact numeric windows, restrict the independent readers to these sample times and lifetime. No claim of general desktop compatibility. A separate full rerun of the released readers is an interoperability check, subject to confirming what their local tools do.

## Evidence discipline

Freeze the source of the two local readers, inputs, tests, expected table and raw local results using SHA-256. Afterwards inspect the retained captures, compare every overlapping case and check the published readers in an isolated working directory. Report local results, retained evidence and producer claims separately. An input-order tie breaker is a negative policy control. Preserve any discrepancy and its denominator. No commitments about live execution follow from this experiment.
