# Same vote, same balances, different terminal events

**ERC-8183 · Follow-up to [ThoughtProof #534](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/534) · 27 December 2026**

The client ends with all 100 test units in both H5 and H14. The evaluator accepted the same No on the same revision at tick 90. Its nine projected events, including their positions, match exactly within each waiting policy. **Only H5 was rejected.** H14 remained submitted at the deadline and later expired through a refund claim.

| Tick | H5 | H14 |
| --- | --- | --- |
| 90 | Accepted No, 100 in escrow | Accepted No, 100 in escrow |
| 97 | The evaluator calls the core to reject. The client receives 100. | No settlement call at this tick. |
| 100 | The core is already in the rejected state. | The evaluator returns `EXPIRED`. The core remains submitted with 100 in escrow. |
| 101 | A refund claim cannot change the terminal state. | A refund claim moves 100 to the client and the core records expiry. |
| Core outcome | `R97` · `JobRejected` | `F101` · `JobExpired` |

The boundary matters. An evaluator’s return value at 100 and the core’s transition at 101 describe separate operations. For a deployed job, inspect the relevant core’s terminal event or a verified terminal state for that job. A final balance snapshot alone loses this distinction.

## Three controls

| Question | Control | Observation |
| --- | --- | --- |
| Was an authorized vote accepted? | H17 / H18 | Both end tick 90 with A appointed. Only H17 records an acceptance for the revision. |
| Did the vote still authorize settlement at the actual execution position? | H32 / H33 | Both record a Yes at 90. At 95 the two cases exchange the order of settlement and an opposing No. The policy decides whether order changes the outcome. |
| Which terminal transition occurred? | H5 / H14 | The same evaluator evidence and the same three balances are consistent with rejection or expiry. |

H4/H13 is the positive-answer counterpart. The same accepted Yes leads to completion at 97 in H4 or expiry on refund at 101 in H13. Here the final balances also distinguish the two cases, because the provider receives 100 in H4 and the client receives 100 in H13.

### Why H32 and H33 test the second question

The wait opens at 95 for a vote accepted at 90. In H32 the settlement call comes first. In H33 the opposing No comes first. Each schedule uses separate transactions sharing a timestamp.

| Policy | H32 · settle first | H33 · No first |
| --- | --- | --- |
| `window` | Completion at 95. The later No sees a terminal job. | The No is late at the cutoff. Completion at 95. |
| `untilSettlement` | Completion at 95. The later No sees a terminal job. | The No records a conflict. Settlement returns `VOID`. The client claims a refund at 101. |

The order and the rule in force at execution are both needed. The event streams for this pair diverge under `untilSettlement`. Under `window` their projected evaluator records match even though the opposing call returned different reasons. This is a separate control from H5/H14.

## Exhaustive comparison of the saved cases

There are 158 cases per policy, comprising H1–H36, 120 permutations and two retry cases. The six legacy and six new silent controls are outside this original 316-row comparison. Each policy contributes 158 × 157 / 2 = 12,403 unordered pairs. No case was compared across policies.

| Per policy | window | untilSettlement |
| --- | ---: | ---: |
| Distinct evaluator inputs | 81 | 81 |
| Pairs with equal evaluator inputs | 189 | 179 |
| Of those, pairs with different terminal kinds | 9 | 7 |
| Pairs still equal after adding balances | 181 | 173 |
| Of those, pairs with different terminal kinds | **1** | **1** |
| Of those equal inputs, same terminal kind at different ticks | 19 | 11 |

H5/H14 is the sole pair in the bold row for both policies. The last row answers a different question. For example H12, H4 and H36 have the same projected evaluator inputs and balances. They complete at 95, 97 and 99 respectively. The finding is specific to this finite corpus and observation model.

## What the two readers used

- Python groups by the complete deployment anchor, runtime hash and ordered evaluator log objects, then optionally adds the final client, provider and escrow balances. It compares JSON bytes directly. The digest in the CSV is a convenient identifier for the log array alone.
- Node.js tests all 24,806 within-policy pairs by structured equality without using Python’s grouping key. It checks the uniqueness claim independently of the Python aggregation. Both readers share the published inputs.
- The event projection includes address, topics, data, removal flag, block number, transaction index and block-wide log index. It excludes block and transaction hashes, the tick schedule, transaction counts, call data, return values, core logs, token logs and the result label. Statements about matching logs apply only to this projection.
- The separate Python trace check applies the pinned [settlement rule](https://github.com/pipavlo82/erc8373-independent-review/blob/c3e2f5d3e02b0a02fc4a6817b232e031918293f6/erc8183-vote-accepted-20261227/study/src/Review.sol#L127-L137) to the preceding recorded state, accepted answer and current tick for each of 324 settlement calls. It checks each recorded terminal kind, tick, status and balance. This stage explicitly uses call evidence.
- The [original collector](https://github.com/pipavlo82/erc8373-independent-review/blob/c3e2f5d3e02b0a02fc4a6817b232e031918293f6/erc8183-vote-accepted-20261227/study/capture.py#L146-L173) encoded the core terminal event as a letter and tick. The saved records contain that normalized label and the frozen calls. This analysis did not collect raw core receipts, execute new transactions or rerun Solidity. It cannot establish the authenticity of a live RPC provider or completeness of an outside log source.
- ThoughtProof reported a reconstruction of all 316 revised vote states. Their code and execution were not inspected here. This separate follow-up checks the published pairs, revised acceptance direction, settlement calls and terminal distinctions.

## Offline replay

Run from the extracted folder. Python 3.12 uses the standard library. The optional second implementation runs under Node.js 22 without any package installation.

```sh
python -I -B test_compare.py
python -I -B compare.py
node pairs.mjs
```

The Python comparison validates the input pins and checks each generated result file. Node prints its pairwise report to standard output. [Sources](sources.json) contains the pinned public paths. [All rows](results/findings.csv) · [Selected controls](results/pairs.json) · [Grouped results](results/summary.json) · [Pairwise results](results/exhaustive.json) · [Manifest](SHA256SUMS)
