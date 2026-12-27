# ERC-8183 · When did the vote count?

[ThoughtProof’s question in #532](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/532) · [Full study](study/README.md) · [Two-line patch](study/VoteAccepted.patch) · [Results](study/results/summary.json) · [Replay ZIP](ERC8183-VoteAccepted-20261227.zip?raw=true) · [SHA-256](ERC8183-VoteAccepted-20261227.zip.sha256)

**The same appointment can precede two different payouts.** In H18 and T1, both principals admitted the same revision and appointed A in the same block. A tried to vote before the appointment took effect. In T1, A then tried again.

| Evidence through tick 90 | H18 | T1 |
| --- | --- | --- |
| Original evaluator | Seven identical event records | Same seven records |
| With `VoteAccepted` | A appointed, no vote accepted for the revision | A appointed, then a fresh Yes accepted |
| Later core result | 100 test units to the client at 101 | 100 test units to the provider at 97 |

The comparison uses the evaluator address, event topics, data, ordering coordinates and removal flag. It excludes block and transaction hashes. In T1 the revision opened in block 13 at transaction 1, log 2. The appointment followed at transaction 4, log 5. The accepted vote appears at transaction 5, log 6. The earlier attempt never counted.

## Try the reader

Extract the ZIP and run these commands from its top-level folder with Python 3.12. Each example ends before settlement. The coverage flag is an explicit assumption supplied by the caller.

```sh
python -I -B reader.py results/examples/instrumented-H18.json --complete
python -I -B reader.py results/examples/instrumented-T1.json --complete
python -I -B reader.py results/examples/instrumented-X3.json --complete
python -I -B replay.py --inspect
```

[H18](study/results/examples/instrumented-H18.json) and [X3](study/results/examples/instrumented-X3.json) have **byte-identical inputs**. In X3 a settlement request took the place of the early vote. No one attempted a revised vote. The logs alone cannot distinguish the two histories. [T1](study/results/examples/instrumented-T1.json) adds the accepted vote.

## What was checked

The [reader](study/reader.py) matched all **316** frozen case and policy combinations using only deployment assumptions and evaluator logs. All 3,136 scheduled steps matched the [previous study](https://github.com/pipavlo82/erc8373-independent-review/tree/6742ae5b97c697e906d7cd78ed9386b9146ec375/erc8183-revision-authority-20261227). Of 40 accepted revision votes, four later conflicted. Acceptance and final settlement are distinct findings.

The local Anvil run covers 328 histories including 12 controls. Forge passed 319 existing tests and eight direct-return checks. The Python reader passed 16 tests. ReceiptOS Verify reproduced seven byte comparisons, including two expected mismatches. This is a local experiment with one pinned evaluator, one revision and a test token. The ERC-8183 core stayed unchanged.

[All rows](study/results/findings.csv) · [Paired cases](study/results/pairs.json) · [Full replay instructions](study/REPLAY.md) · [Source pins](study/sources.lock.json) · [Checksums](study/SHA256SUMS)

For a visual comparison, open `comparison.html` from the extracted ZIP. It works offline.
