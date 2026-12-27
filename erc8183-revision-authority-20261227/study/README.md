# When can the same reviewer vote again?

**ERC-8183 · Local experiment · 27 December 2026**

[Open the interactive comparison](explorer.html) · [Main results](results/matrix.csv) · [Order tests](results/orders.csv) · [Replay](REPLAY.md)

[ThoughtProof asked in #530](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/530) what could restore an evaluator’s authority after a qualifying conflict when the work changes. [The preceding reply](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/529) distinguishes a conflict that counts under the policy from a later contradiction kept as evidence.

**My proposed rule is to check authority at the instant the vote is accepted.** Give a revised deliverable its own evaluation round under the conditions fixed at job creation. Name who can admit the new version and who can assign its reviewer. Keep the original conflict on record. A new digest establishes a change in bytes. The new round needs evidence of authority as well.

## Two calls decide who receives 100 units

In each fresh copy of the job, A votes Yes at tick 85 and No at 89. The second vote falls inside the five-tick window and disqualifies A for that original decision. The client and provider then agree to admit a file that differs by one byte. The provider nominates A for this revision. One consent is still missing.

| At tick 90 in execution order | H17 | H18 |
|---|---|---|
| Next call | Client confirms A | A votes Yes |
| Following call | A votes Yes | Client confirms A |
| State after both calls | A appointed, Yes counted | A appointed, no vote counted |
| Settlement at 97 | 100 to provider | 100 still in escrow |
| Refund claim at 101 | Already completed | 100 to client |

Both waiting policies produced this split. H18 returns `NO_MANDATE` on the early vote. The subsequent appointment leaves that vote ineligible. An additional call by A after appointment still works at 90 (T1). At 91 the same new call is too late (T2). These are direct calls by simulated actors.

A record containing only the revised digest, final reviewer and a timestamp of 90 would lose the decisive distinction. A reader needs the accepted vote’s execution order relative to the completed appointment. For external records, publish an ordered link to the authorizing action, including a call or event position when the same timestamp covers both.

## Which part is ERC-8183?

The [draft state machine and roles](https://github.com/ethereum/ERCs/blob/a078cab5cc8e9581c15f76c091ed96eed28f02f7/ERCS/erc-8183.md#L42-L58) give the job one evaluator. A funded job can be submitted once. The [pinned ACPCore](https://github.com/erc8183/erc8183-reference/blob/693097f1ac8a32770aed2576039ac41252f2caad/contracts/ACPCore.sol#L163-L181) rejected a second submit with `ACPCore: job not Funded` in our control.

A single contract holds the evaluator role throughout. Reviewers A and B operate inside it. The contract tracks one authorized revision internally while the core stays Submitted. Its initial criteria, possible reviewers, permission for A to return and timing policy are fixed before the job opens. The client binds the job before funding. Another profile could issue one explicit grant that covers both admission and appointment. This experiment tests the two actions separately.

## Evidence

| Test | What was observed |
|---|---|
| [ThoughtProof Foundry-03](https://github.com/ThoughtProof/erc8183-reference/tree/b575643ec7b63c8b5f0d7d949ff9e3d08940c673/TP8183-B01T-Foundry-03-G5-G6-Review) | 72 baseline jobs, 444 steps. The full JSONL for each job matched both published runs byte for byte. G5 and G6 stay void under both waiting policies. The five deliberately modified evaluators were outside this rerun. |
| [Main experiment](cases.txt) | 36 scenarios under two waiting policies. All 72 outcomes and appointments matched the local forecast. All 692 recorded steps matched the Python model. |
| [Order and retry controls](results/orders.csv) | 120 orders plus 2 retry controls per policy. All 244 traces and 2,444 steps matched the model. A separate ordering calculation matched all final appointments and outcomes. |
| [Solidity tests](test/Harness.t.sol) | 316 scenario tests, one second-submit control and two fuzz properties, 128 trials each. Forge reported 319 passing tests in the extension. |
| [ReceiptOS Verify and RVR](results/receiptos.json) | Seven digest checks reproduced. Five agreed with their targets. Two mismatches were intentional. The checks concern artifact bytes. |

The two EVM test sets overlap intentionally. H17 and H18 reappear in the permutation set. The counts measure executions. Several share the same stimuli. One operator ran the comparison with the upstream discussion and baseline outcomes visible.

## What changes across policies

- **H2 / H4 / H6** — Accepting the revision alone leaves the reviewer seat empty. Appointing A works if the creation policy allows a return. Both parties naming A still fails under a replacement-only policy.
- **H7 / H8** — When the mandate names B, only B’s vote counts.
- **H5 / H18** — Rejection and expiry both return 100 to the client. Their terminal events and reasons differ.
- **H16** — A qualifying conflict at 94 leaves no time for this revision path. The first-vote deadline is still 90.
- **H19 / H29 / H33** — Only these three main cases changed terminal outcome between policies. At the exact cutoff, Cutoff keeps the first Yes. Until Settlement counts an opposing vote if it comes before settlement.

## Why exactly four orders pay

The client and provider can accept the version in either order. They can then appoint A in either order. With one vote and no retries, A must vote last. That gives 2 × 2 × 1 = **4** successful orders out of 120 for each policy. Placing the vote in any of the four earlier positions in each valid consent sequence gives **16** final appointments without a valid vote. The remaining **100** sequences fail to appoint A.

This is a complete count for one five-call design. It says nothing about the frequency of these orders on a real network. The [method](METHOD.md) records the initial counting error and its correction.

## Limits

This is a synthetic application policy exercised in a local EVM with a test token. The experiment does not establish actual signer identity, independence of the parties, the quality of the new work, or how a live sequencer orders transactions. The harness checks the initial submission event. The evaluator relies on its configured job inputs and a simulated observer. The draft does not prescribe a revision mechanism or these deadlines.

See [method and trace schema](METHOD.md), [source pins](sources.lock.json), [baseline results](results/baseline.json) and [manifest](SHA256SUMS).
