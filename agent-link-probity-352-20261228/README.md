# Agent Link · Can the reader tell which event came first?

Pavlo Tvardovskyi (@pipavlo82) · 28 December 2026 UTC · [Probity Open Evidence Lab #352](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8136220489) · [Agent Link lab](https://github.com/hdxdfff/agent-link-community/tree/d67e0a9860a0620ffcb4191c1303a0fbedb2fabd/first52/lab/request)

[Full study](study/README.md) · [Case matrix](study/results/matrix.csv) · [Fresh Windows capture](study/results/local-release-windows.json) · [Signed references and orderings](study/results/orders.json) · [Download ZIP](Agent-Link-Probity-352-20261228-EN.zip?raw=true) · [ZIP checksum](Agent-Link-Probity-352-20261228-EN.zip.sha256)

**Both file orders require review.** The provider acknowledged a stop request. The caller accepted an answer. Each file verifies on its own. Together they contain seven distinct signed statements because the same provider claim appears in both files.

| Input | Signed payloads | Result |
|---|---:|---|
| Stop acknowledgement | 3 | `provider_saw_stop` |
| Acceptance | 5 | `caller_accepted` |
| Both files, either order | 7 | `review_required` / `conflict` |
| Changed acknowledgement with acceptance, either order | — | No verdict, exit 1 and empty stdout |

All seven signed timestamps are equal. The references allow **nine possible orders**. Five place the acknowledgement before acceptance and four allow the reverse. These counts describe the structure of this synthetic example. They give no estimate of which event occurred first. The receipts grant no permission and leave execution and billing effects unknown.

## Reproduce the comparison

The [Python](study/independent/reader.py) and [Node.js](study/independent/reader.mjs) readers agreed on all 32 cases. The two released readers matched **34/34** checks in a fresh capture and **64/64** in the expanded run, including those 34. Choosing only the first or last file failed 14 of the original 34 checks. The [recorded controls](study/results/comparison.json) identify each mismatch.

From the `study` directory or the unpacked review folder, check the recorded results and recompute the order counts with Python 3.10 or later.

```sh
python -B verify.py
```

To verify the signatures afresh, follow the [full replay instructions](study/README.md#replay) with the original [First Link MCP 1.3.0 archive](https://github.com/hdxdfff/agent-link-community/releases/download/first-link-mcp-v1.3.0/AgentLink-First-Link-MCP-1.3.0.zip). The review ZIP contains this study's code and evidence. The upstream release is a separate input.

**Scope.** One external review with AI assistance. The expected outcomes were public. The new readers, tests and results were [recorded locally](study/results/FIRST.json) before inspecting the project implementations and retained run contents. The supplied Windows and Ubuntu captures were rescored as data. The fresh runs were on Windows AMD64. No live endpoint or private receipt was used.
