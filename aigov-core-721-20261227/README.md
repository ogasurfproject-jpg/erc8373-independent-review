# AIGov Core · Did the ticket actually change?

[Open Evidence Lab invitation](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8130642757) · [Full report](study/README.md) · [Results](study/evidence/reader.json) · [Replay ZIP](aigov-core-721-20261227.zip?raw=true) · [ZIP checksum](aigov-core-721-20261227.zip.sha256)

**Two approved calls produced successful receipts with the same result digest. Only one changed a ticket.** In this additional test the performer returned `{"acknowledged":true}` in both cases. The receipts had different authorization IDs. With the original quickstart’s `changed` flag, the result digests differ.

| Ticket before | Review | Call endpoint | Decision | Invocations | Receipts | Ticket after |
|---|---|---|---|---:|---:|---|
| Pending | Approved | Reachable | ALLOW | 1 | 1 | Resolved |
| Resolved | Approved | Reachable | ALLOW | 1 | 1 | Resolved |
| Pending | Approved | Unreachable | INDETERMINATE | 0 | 0 | Pending |
| Pending | Rejected | Reachable | DENY | 0 | 0 | Pending |

The first two rows use the acknowledgement-only response. The third is the control I would add to the quickstart. Starting with a pending ticket leaves a real opportunity to observe a transition. In the original sequence, the ticket was already resolved when the call endpoint became unreachable.

The [unmodified quickstart](https://github.com/AIGovDev/aigov-core/tree/be05d0169913d5410ec3ec11a75c5a4262fe89ac/examples/authorization-quickstart) passed [4 scenarios and 22 checks](study/evidence/baseline.log). A [separate harness](study/replay/experiment.py) ran eight cases twice, with 44 SDK/Core checks per run. A [read-only observer](study/replay/observer.py) captured the ticket state at five points in each case. The [Node.js reader](study/replay/check.mjs) verified eight signed authorizations across the two runs and rejected all twelve inconsistent copies. A fresh [end-to-end repeat](study/evidence/roundtrip/reader.json) returned the same normalized results.

## Check the evidence offline

From this directory with Node.js 22, run the following commands. The ZIP contains the same files as `study/`. If using the ZIP, run the commands from its extracted directory and omit the `cd study` step.

```sh
cd study
node replay/check.mjs
node replay/check.mjs evidence/roundtrip
```

[Full replay instructions](study/README.md#reproduce-the-finding) · [Source pins](study/evidence/sources.json) · [File hashes](study/SHA256SUMS)

The experiment used the published Core build at [b5c898ec](https://github.com/AIGovDev/aigov-core/commit/b5c898ec5218e21e39a0e42031c149a6f3a33e9d), a simulated reviewer and a local SQLite ticket on the same host. No independent source build or production service was tested. The package includes synthetic evidence and public test keys. The Core binary, SDK and third-party dependencies are fetched separately for a full replay.

ZIP SHA-256 `0abecd988f67bfbe9ef3ef84ea762aaeb55ddcb3a75228b8b0f7bcba70ac6478`
