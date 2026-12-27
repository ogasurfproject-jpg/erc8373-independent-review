# ERC-8183 · Does the appointment precede the vote?

[Question in #530](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/530) · [Replay ZIP](ERC8183-Revision-Authority-20261227.zip?raw=true) · [SHA-256](ERC8183-Revision-Authority-20261227.zip.sha256) · [Full study](study/README.md) · [Trace table](study/results/matrix.csv)

**Check who had authority when the vote was accepted.** In two executions the job, criteria, revised bytes, final reviewer and timestamp all match. Reversing two calls changes who receives the 100 test units.

| Event | H17 | H18 |
| --- | --- | --- |
| Tick 85, then 89 | A votes Yes, then No | A votes Yes, then No |
| Tick 90, common prefix | Both parties admit the revision. Provider nominates A. | Both parties admit the revision. Provider nominates A. |
| Tick 90, last two calls | Client confirms A, then A votes Yes | A votes Yes, then client confirms A |
| Settlement at 97 | 100 to provider | No eligible vote. Escrow still holds 100. |
| Refund claim at 101 | Job already completed | 100 to client |

Both waiting policies produced the same split. In H18 the early vote returned `NO_MANDATE`. An additional vote after appointment at tick 90 worked. A fresh vote at 91 missed the original deadline.

The [draft](https://github.com/ethereum/ERCs/blob/a078cab5cc8e9581c15f76c091ed96eed28f02f7/ERCS/erc-8183.md#L42-L58) gives the job one evaluator. The [unchanged Core](study/vendor/erc8183-reference/contracts/ACPCore.sol) received one submission. The [experimental evaluator contract](study/src/Review.sol) manages the revised round internally. This is one proposed policy. A creation rule could authorize a single action that explicitly covers both admission and appointment.

## Reproduction

- [Foundry-03 baseline](study/results/baseline.json) — All 72 local JSONL traces matched both published runs byte for byte. This covers the baseline arm of [ThoughtProof’s archive](https://github.com/ThoughtProof/erc8183-reference/tree/b575643ec7b63c8b5f0d7d949ff9e3d08940c673/TP8183-B01T-Foundry-03-G5-G6-Review).
- [36 scenarios](study/cases.txt) — Two timing policies per scenario. Python and the local EVM agreed across 692 steps.
- [Call ordering](study/results/orders.csv) — Per policy, 4 of 120 orders paid the provider, 16 appointed A without a valid vote, and 100 ended without appointment. Two additional retry controls per policy bring this set to 2,444 steps. The [method](study/METHOD.md) explains the initial manual miscount and its correction.
- [ReceiptOS Verify](study/results/receiptos.json) — The RVR adapter reproduced five matching and two deliberately mismatched byte comparisons. Authority follows from the recorded calls and the chosen policy.

Download the ZIP and open `explorer.html` locally to compare nine pairs and inspect the 120 orders. Run `python -I -B replay.py --inspect` in the extracted folder for a Python-only check. See the [replay guide](study/REPLAY.md) for the 319 Forge tests, the ReceiptOS adapter, and the optional upstream baseline. The [source pins](study/sources.lock.json) identify each input. The files in `study/` match the ZIP contents.

Study ZIP SHA-256 · `cce3037823989a40b4e104c622e9f3bcd09efae67ab416ed2034bfa281bf5782`

Pavlo Tvardovskyi · 27 December 2026 · AI-assisted implementation and writing. One operator ran these local simulations with synthetic callers. Actual signer independence, deliverable quality and live transaction ordering remain outside the experiment. Third-party licenses and notices are retained in the package.
