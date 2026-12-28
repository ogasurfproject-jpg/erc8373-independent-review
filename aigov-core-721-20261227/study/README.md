# AIGov Core · What changed after approval?

**Independent local reproduction of [PR 721](https://github.com/AIGovDev/aigov-core/pull/721) and an eight-case regression experiment**

Pavlo Tvardovskyi (@pipavlo82) · 27 December 2026 UTC · Synthetic ticket T-17 · Local review

An approved call ran once and produced a successful receipt in each of two fresh fixtures. Both returned `{"acknowledged":true}`. Only the pending ticket changed. The two receipts had the same **result digest** and different authorization IDs. Reading the ticket before and after execution distinguishes those cases.

The original quickstart returns a more informative `changed` flag. Its two result digests differ. The identical-digest pair is an extra test of what a success acknowledgement establishes, with no change to Core or its SDK.

## Reproduce the finding

From this directory with Node.js 22, run the offline reader. It uses built-in modules and opens the supplied evidence files locally.

```sh
node replay/check.mjs
```

The [saved reader output](evidence/reader.json) contains all eight normalized rows and the names of the 12 rejected controls. To run the actual services from the public archive in three isolated containers, use Python 3.12, Node.js 22 and Docker for Linux x86-64. Use a new sibling output directory.

```sh
python3 replay/replay.py ../aigov-local-run --public
```

Omit `--public` to fetch the same inputs with authenticated GitHub CLI. Optionally add `--compare-ci` to download both original CI artifacts with GitHub CLI while available. That extra check depends on GitHub artifact retention. The release path works without those artifacts. The driver writes a new output directory, builds a local Docker image and leaves the captured results for inspection.

Setup uses the network to fetch public files, the base image, Debian packages and pinned dependency wheels. The runtime uses a non-root UID, a read-only root filesystem, read-only mounts, a disposable temporary filesystem and loopback only. The runner checks the archive, all 12 manifest entries, the three runnable PR inputs and 38 wheel digests. The Python image is pinned, while Debian package availability can change. The driver compares the normalized output, allowing new keys, run identifiers and timings.

The [fresh end-to-end repeat](evidence/roundtrip/runtime.json) fetched the public release over HTTPS and compared both original CI downloads. Its [normalized findings](evidence/roundtrip/reader.json) match the saved reader output byte for byte. Recheck the second pair separately with `node replay/check.mjs evidence/roundtrip`. Each pair uses two new service instances. The two pairs exercise the same eight cases.

## Unmodified upstream run

[Monika Dvorackova’s invitation in Open Evidence Lab](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8130642757) asked for a reproduction or a focused regression. The [original quickstart](https://github.com/AIGovDev/aigov-core/tree/be05d0169913d5410ec3ec11a75c5a4262fe89ac/examples/authorization-quickstart) passed **4/4 scenarios and 22/22 SDK/Core checks**. [Captured output](evidence/baseline.log)

| Scenario | Decision | Executed | Receipts | Ticket state | State changes |
|---|---|---:|---:|---|---:|
| Review rejected | DENY | 0 | 0 | pending → pending | 0 |
| Approved | ALLOW | 1 | 1 | pending → resolved | 1 |
| Already resolved | ALLOW | 1 | 1 | resolved → resolved | 0 |
| Call endpoint unreachable | INDETERMINATE | 0 | 0 | resolved → resolved | 0 |

The original sequence shares one ticket. The last case starts after resolution. To test whether an actionable ticket stays untouched, the added experiment also starts the failure case from pending.

## Separate regression experiment

Each row has its own ticket database, executor database and run ID. Each matrix starts a fresh Core, PostgreSQL cluster and test key. [Capture A](evidence/matrix-A.jsonl) and [capture B](evidence/matrix-B.jsonl) agreed on all eight normalized rows. Each passed **44/44 SDK/Core checks**. These are repeats of the same eight cases.

| Initial state | Review and call | Return data | Decision | Invocations | Receipts | Final state | Transitions |
|---|---|---|---|---:|---:|---|---:|
| pending | reject | — | DENY | 0 | 0 | pending | 0 |
| pending | approve | changed=true | ALLOW | 1 | 1 | resolved | 1 |
| pending | approve, unreachable | — | INDETERMINATE | 0 | 0 | pending | 0 |
| pending | approve | acknowledged=true | ALLOW | 1 | 1 | resolved | 1 |
| resolved | reject | — | DENY | 0 | 0 | resolved | 0 |
| resolved | approve | changed=false | ALLOW | 1 | 1 | resolved | 0 |
| resolved | approve, unreachable | — | INDETERMINATE | 0 | 0 | resolved | 0 |
| resolved | approve | acknowledged=true | ALLOW | 1 | 1 | resolved | 0 |

**Only the return data contract changes between the two approval pairs.** With the acknowledgement-only response, the performer truthfully confirms it handled the call. The shared SHA-256 of the canonical result bytes is `d06de181e00f95b13dba28fafee631cbb8e0a3cc44387a783b766df3bf0feb5e`. Both recorded outcomes are `success`. The receipts remain distinct. No equivalence of full receipts is implied.

**Reader detail.** Both review decisions use the exported event type `human_approved`. The two rejection rows carry `payload.decision = "reject"`. The unreachable rows carry `"approve"` and the SDK returns `INDETERMINATE` at call submission. A consumer should read the decision field and keep review, authorization, invocation, receipt and state as separate observations.

## What was independently checked

- The [matrix harness](replay/experiment.py) reuses the pinned service bootstrap and the SDK. It supplies its own cases, performer and per-ticket SQLite fixture. Five observations capture the initial state, request, review, call decision and final state. A [separate Python process](replay/observer.py) reads each snapshot through a read-only SQLite transaction. The evidence records the row itself, a committed invocation ID and an update trigger's old and new states. An in-memory callback list also counts attempts.
- The [Node.js reader](replay/check.mjs) uses no SDK. It verifies all **eight Ed25519 authorizations** across the two captures against the corresponding disposable public keys. It recomputes the argument binding, execution ID and result digest. It checks run, reviewer event, call record hash, receipt linkage, named SDK check results and observed transitions. It associates events by ID without interpreting export positions as timestamps.
- Twelve modified copies test the reader, including a missing final observation, swapped receipt payload, change before execution and missing transition. All twelve were rejected. These are local consistency checks and add no Core scenarios.
- The [source inventory](evidence/sources.json) records SHA-256 values measured after download. The binary, SDK wheel, environment file and original checksum file matched both extracted [CI outputs](https://github.com/AIGovDev/aigov-core/actions/runs/51625865546). CI archive digests are GitHub metadata. The [release](https://github.com/AIGovDev/aigov-integrations/releases/tag/core-repro-b5c898ec) identifies the first PR revision in its provenance. The launcher, runner and constraints match the reviewed head byte for byte. The validation notes changed.

## Scope and limits

| Component | Pin or environment |
|---|---|
| Quickstart PR head | `be05d0169913d5410ec3ec11a75c5a4262fe89ac` |
| Staging base | `a088a33dbfdc5c4125a034b6b35bd9bee056486d` |
| Historical Core and SDK | [`b5c898ec5218e21e39a0e42031c149a6f3a33e9d`](https://github.com/AIGovDev/aigov-core/commit/b5c898ec5218e21e39a0e42031c149a6f3a33e9d) |
| Environment | Linux x86-64, Debian 13 container, Python 3.12.16, PostgreSQL 17.12, SQLite 3.46.1, SDK 0.4.0rc1, Node.js 22.15.0 |

This is a replay of a published build with a separately written observer and reader. It does not establish an independent build from source, a current staging result, a production guarantee or a five-minute performance claim. The original and extended tests used predownloaded dependency wheels.

The simulated reviewer and observer share the same test host. The observer measures committed ticket changes under a single writer. A no-op can still write bookkeeping records. The unreachable case switches the client endpoint for the call only. The original view remains available for evidence collection. Core and the SDK supply the chain checks. The offline reader checks projected links and bindings, without recomputing the full original ledger or establishing an external trust root. The signatures cover the synthetic authorizations. SQLite snapshots are local observations.

## Suggested regression

Keep the pending/unreachable row next to the approved/pending positive control. Require zero performer calls, zero receipts and an unchanged pending ticket on the unreachable path. Keep the acknowledgement pair to show why a digest of a successful return cannot by itself establish a committed ticket change.
