# Can a reader tell when a vote counted?

**ERC-8183 · Local evaluator experiment · 27 December 2026**

[Compare the traces](comparison.html) · [Two-line change](VoteAccepted.patch) · [Results](results/summary.json) · [Replay guide](REPLAY.md)

[ThoughtProof asked in #532](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/532) whether a reader could check the order of a revision, an appointment and a vote without replaying the calls. **Yes, for accepted votes in this evaluator, given a trusted deployment and a complete log stream.** Rejected attempts require separate evidence.

The experiment adds two lines to a copy of [the evaluator from #531](https://github.com/pipavlo82/erc8373-independent-review/tree/6742ae5b97c697e906d7cd78ed9386b9146ec375/erc8183-revision-authority-20261227). The [ERC-8183 core](https://github.com/ethereum/ERCs/blob/a078cab5cc8e9581c15f76c091ed96eed28f02f7/ERCS/erc-8183.md) stays unchanged. One contract evaluates the job, one submission reaches the core, and one revised round is possible inside that evaluator. All transfers use a local test token.

## The two histories that looked alike

The original reviewer A cast conflicting votes on the original work. At tick 90 the client and provider admitted a revision. Their policy allowed A to return after both principals agreed to appoint A for this revision. Each operation at that tick ran in a separate transaction in one local block.

| Case | What the calls did at tick 90 | Revised acceptance visible after the patch | Later core result |
| --- | --- | --- | --- |
| H17 | Appoint A, then A votes Yes | Yes at transaction 4 | 100 units to the provider at 97 |
| H18 | A tries to vote Yes, then the client completes A’s appointment | None | 100 to the client on a refund claim at 101 |
| T1 | H18, then A votes Yes again in the same block | Yes at transaction 5 | 100 to the provider at 97 |

The **original H18 and T1 evaluator logs were identical** in the fields read here. Each contained seven records through tick 90. The extra call in T1 left no evaluator event. The full transactions and receipts differ.

With the patch, T1 contains all eight H18 records followed by one event for the revision. The additional record common to both cases is the accepted vote on the original work at tick 85. In block 13 the revised round in T1 opened at transaction 1, log 2, A was appointed at transaction 4, log 5 and the new vote was accepted at transaction 5, log 6. All indices are zero-based. The first attempt acquired no authority from the later appointment.

## The rule under test

The following event is emitted once, immediately after recording the first accepted answer for each scope.

```solidity
event VoteAccepted(bytes32 indexed scope, address indexed reviewer, bool answer);
```

A reader checks the pinned evaluator address and the scope derived from the job, policy, parent and revised content. It follows `VersionOpened`, `ActorAppointed` and `VoteAccepted` in order of block number, transaction index and block-wide log index. The reviewer on the acceptance must match the appointee for that scope. The reader retains any later qualifying `Conflict`. An accepted No is a real vote. Final settlement still depends on the waiting policy, conflict history and a separate call.

The reader uses the pinned contract’s enforcement of consent. It receives no transaction inputs, execution traces, call results, state queries, final balances or case identifier. The separate audit compares its findings with the frozen call outcomes and compares the later core result with the test-token balances.

## Why a missing event has a narrow meaning

| Revised-round action | Direct result | Evaluator event projection |
| --- | --- | --- |
| H18 · vote before appointment | `NO_MANDATE` | Same as X1 and X3 |
| X1 · vote on the old scope | `STALE_ROUND` | Same as H18 |
| X3 · request settlement instead of voting | `NO_VERDICT` | Same as H18 |
| X2 · repeat the accepted H17 vote | `REPEAT` | Same as H17 |

H18, X1 and X3 have identical [event-only inputs](results/examples) even with positions preserved. This set contains two unsuccessful vote attempts with different reasons and a run with **no revised vote attempt**. The event establishes acceptance. Auditing attempts or reasons needs a distinct trace, explicit attempt record or direct return. Unknown coverage gives `INDETERMINATE`. A legacy deployment gives `UNOBSERVABLE` for this property.

## Evidence

- **316/316** case and policy combinations matched the prior call-level record. These comprise 36 H cases, 120 orderings and two retry controls under each of two waiting policies. All **3,136** scheduled steps and five derived files matched the frozen study. This comparison concerns behavior, not gas or bytecode equality.
- The 316 runs produced **356** acceptance events, 316 on the original scope and 40 on a revision. Four of those 40 revised acceptances later conflicted. Across the full matrix there were 33 completions, two rejections and 281 refunds.
- Of the 120 permutations under **each** policy, 20 ended tick 90 with A appointed. Only four had a revised acceptance. The separate call record explains the other 16, with eight `NO_ROUND` and eight `NO_MANDATE`.
- The local Anvil capture covers **328 runs** including six legacy and six extra control runs. The collector matched RPC event queries against 2,932 scenario transaction receipts and captured 2,017 evaluator events. Setup receipts are excluded from those counts.
- Forge passed 319 existing tests and eight direct-return controls. The Python reader passed 16 tests. [ReceiptOS Verify](results/receiptos.json) reproduced seven byte comparisons, five equalities and two expected differences. This checks serialized findings and projected logs. The authority logic lives in [reader.py](reader.py).

The input is synthetic. One operator ran all local checks. The harness supplies deployment and coverage assumptions. The experiment does not establish identity, independence of the parties, completeness of a third-party RPC service, finality on a live chain or the quality of the deliverable. The 72 upstream baseline jobs were reported in [#531](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/531) and are outside this new run.

[Per-run findings](results/findings.csv) · [Paired cases](results/pairs.json) · [Compressed capture](results/logs.json.gz) · [Source pins](sources.lock.json) · [Checksums](SHA256SUMS)
