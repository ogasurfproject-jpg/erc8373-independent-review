# ERC-8183 · What proves how a job ended?

[Discussion with ThoughtProof, #534](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/534) · [Full analysis](study/README.md) · [Replay ZIP](ERC8183-Terminal-Evidence-20261227.zip?raw=true) · [ZIP checksum](ERC8183-Terminal-Evidence-20261227.zip.sha256)

**The client got all 100 units back in both H5 and H14. Only H5 was rejected.** The two cases have the same nine projected evaluator events, down to their positions. H5 ended at tick 97. In H14, `settle()` returned `EXPIRED` at 100 with all 100 units still in escrow. The refund claim at 101 caused the core to record expiry.

Out of **12,403 pairs under each waiting policy**, H5/H14 was the only pair per policy with matching evaluator inputs and final balances but different kinds of terminal transition. To distinguish the two outcomes, a reader needs evidence from the core, such as the terminal event for that job.

## Three questions for a reader

| Question | Cases | What distinguishes them |
| --- | --- | --- |
| Was the vote authorized when accepted? | H17 / H18 | Both end tick 90 with the same appointment. Only H17 records an accepted vote. |
| Did the vote still authorize settlement? | H32 / H33 | At tick 95, settlement and a conflicting No switch order. Under `untilSettlement` the order changes the outcome. Under `window` both jobs complete. |
| How did the job end? | H5 / H14 | The core distinguishes rejection at 97 from expiry on claim at 101. |

H4/H13 is the companion control for an accepted Yes. The evaluator evidence matches, but the provider receives 100 in H4 and the client receives 100 in H13.

## Reproduce the comparison

Run these commands from the extracted ZIP folder or from [study](study/). Python 3.12 and Node.js 22 need no additional packages.

```sh
python -I -B test_compare.py
python -I -B compare.py
node pairs.mjs
```

Python checks the recorded state before all 324 settlement calls and groups cases by the evidence visible to a reader. Node.js enumerates the 24,806 within-policy pairs directly. Both use the same frozen inputs. The analysis uses projected events, recorded calls and normalized core outcomes. It covers this corpus only. No new Solidity execution or raw receipt collection was performed.

[All 316 rows](study/results/findings.csv) · [Selected cases](study/results/pairs.json) · [Python results](study/results/summary.json) · [Node.js results](study/results/exhaustive.json) · [Source revisions](study/sources.json) · [File hashes](study/SHA256SUMS)
