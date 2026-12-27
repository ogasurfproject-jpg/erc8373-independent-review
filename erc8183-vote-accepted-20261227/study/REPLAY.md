# Reproduce the accepted-vote experiment

Extract the package to its own folder. Use the commands below from that folder, with LF line endings. The test uses a local chain with synthetic accounts. It requires no wallet, private RPC or live network.

## Read two examples before settlement

Python 3.12 and its standard library are sufficient. These saved files end at tick 90. Each contains a trusted deployment anchor and an array of evaluator logs.

```sh
python -I -B reader.py results/examples/instrumented-H18.json --complete
python -I -B reader.py results/examples/instrumented-T1.json --complete
python -I -B reader.py results/examples/instrumented-X3.json --complete
python -I -B reader.py results/examples/legacy-H18.json --complete
python -I -B reader.py results/examples/instrumented-T1.json
```

Expect `APPOINTED_NO_ACCEPTANCE`, `ACCEPTED`, `APPOINTED_NO_ACCEPTANCE`, `UNOBSERVABLE` and `INDETERMINATE` in that order. The final invocation omits the coverage assertion. Only pass `--complete` when you can account for the entire evaluator log range under test. No list of events can certify its own completeness.

## Inspect the saved experiment

```sh
python -I -B replay.py --inspect
```

This validates the package manifest and frozen base ZIP, runs the 16 Python reader tests, reads all 328 saved streams, compares the findings with the original 316 call records and regenerates the examples, figures, CSV and case comparisons in memory. The ZIP includes the SHA-256 manifest for the package contents. Compare the outer archive hash with a separately obtained pin when provenance matters. Inspection skips Solidity execution and native ReceiptOS recomputation.

## Rebuild and capture

The full run used Python 3.12.10, eth-abi 6.0.0b1, pycryptodome 3.23.0, Node.js 22.15.0, Forge and Anvil 1.7.1, and native Solc 0.8.24+commit.e11b9ed9 with the Shanghai target. Use a virtual environment with the two packages in [requirements.txt](requirements.txt) if needed. Make sure the same Python is available as `python` on PATH for the native RVR adapter. Foundry must be on PATH or in the default Foundry bin folder. The runner locates Solc in common SVM folders or on PATH and also accepts `--solc PATH`.

```sh
python -I -B replay.py
```

The full runner extracts the frozen archive under a fresh temporary directory, builds both contracts, runs the original 319 Forge tests against the instrumented copy and executes eight additional direct-return checks. It then starts isolated local Anvil instances on 127.0.0.1 with chain ID 31337. The original upstream Foundry-03 baseline archive is unnecessary.

- The same evaluator code handles both rounds. The original and revised scopes bind to one local job. The creation policy selects a five-tick cutoff or conflict tracking through settlement, and determines whether A may return. The actor replacement cases use B.
- The Anvil setup spreads job creation, binding, budget, approval, funding and submission across ticks 1 through 6. The original Forge harness submits at tick 1. Both activate at 79. Comparison covers the scheduled operations that follow activation. A fresh snapshot isolates each run.
- The collector mines a distinct block for each tick and orders the calls in separate transactions within it. It checks the block time, transaction order, status and receipts, then compares the evaluator events in the receipts with the full `eth_getLogs` result on the same node. The observation at tick 100 produces no transaction. A claim after a terminal transition can revert as expected.
- Each projected log retains emitter, topics, data, block number, transaction index, log index and the removed flag. Full receipts, transaction hashes and block hashes stay outside the projection. Separate snapshots can reuse numeric coordinates. The archive does not claim that different branches share a block hash.
- The event reader takes the configured evaluator, parent, revision, content digest, eligible reviewers and version flag as trusted input. It assumes the pinned contract enforces both consents. A collector for a live chain would need independent assurances about the deployment, canonical block range and coverage. The recorder stores each runtime code hash with its group.
- The audit computes the event findings before loading the reference call rows. It checks every acceptance slot, scope, actor and Boolean answer. It separately matches the terminal transition and balances. CSV positions use `block.transaction.log`. A blank answer means no observable acceptance on the revision. C, R and F denote completion, rejection and refund, followed by the tick.
- Both the fresh capture and saved capture use sorted, compact JSON plus LF. The uncompressed SHA-256 must match [the summary](results/summary.json). Seven native ReceiptOS Verify checks use compact, sorted-key JSON without the trailing LF and the pinned RVR equality profile. These byte comparisons cover the 316 findings together and selected pairs under the window policy. The Python audit checks both policies. The standalone example files include an anchor and indentation, so their hashes differ from the log-array digests.

For complete source and license details see [the source pins](sources.lock.json), the unmodified nested base archive and its vendor notices. The original study and the new experiment have separate manifests.
