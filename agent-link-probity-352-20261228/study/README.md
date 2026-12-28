# Agent Link · one request, two signed histories

Independent comparison for [Probity Open Evidence Lab #352](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8136220489) · 28 December 2026 UTC · Pavlo Tvardovskyi (@pipavlo82), with AI assistance

**Both orders lead to review.** The provider signed an acknowledgement of a stop request. The caller signed acceptance of an answer. Both histories bind to the same request code. All eight signature occurrences in the pair verify. The provider claim appears in both files, leaving **seven distinct signed payloads**. Reversing the files preserves all seven references and the entire released report.

| Request | What the reader can establish |
|---|---|
| Did the provider acknowledge the stop? | Yes, in the signed sample. |
| Did the caller accept an answer? | Yes, in the other signed sample. |
| Which came first? | The signed references and times leave both orders possible. |
| Does either record authorize further action? | No. Authorization remains `none`. |
| Did execution or billing stop? | Both effects are unknown. The contents of the encrypted response were not evaluated. |

The policy treats the pair as conflicting histories and calls for review. Both observations could be true. The fixtures are alternative synthetic histories for one request. They do not show that a relay admitted both or that either event took effect.

## What ran

| Evidence | Checks | Result |
|---|---:|---|
| New local readers written from the portable rules and example shapes | 32 per language | Python and Node.js agreed on every reading, including reference sets and rejection reasons. |
| Fresh Windows capture with the project's pinned capture script and released readers | 17 × 2 | **34/34** matched our readings and passed the project's scorer. |
| Separate Windows run with the same released readers under our expanded harness | 32 × 2 | **64/64** matched. The 34 overlapping outputs exactly matched the fresh capture, including diagnostics and line endings. The remaining 30 are additional checks. |
| Project's retained Windows and Ubuntu reports, rescored as data | 34 per report | **34/34 each** under both scorings. The project ran these two environments. |
| Project's scorer regression suite | 7 | **7/7** passed locally. |

The denominators overlap. Each reader sees six clean single or duplicate cases, six ordered conflicts, 12 wrong-code controls and eight controls containing a changed acknowledgement. Rejection is the expected result for the last 20 cases. A rejected comparison yields no verdict.

**Independence.** The published rules, expectations and control descriptions were visible in advance. The two local readers and their tests were written in the same review session using standard Ed25519 APIs. They are separate implementations under one operator. They share a test harness and may share underlying library code. Their scope is the exact sample encoding, times, lifetime and encrypted field lengths. No new signing, decryption, live relay requests, private receipts or production authorization were involved.

## What the controls establish

| Files, either order | Shared payloads | Unique payloads | Released state and outcome |
|---|---|---:|---|
| Stop + acceptance | Claim | 7 | `review_required` / `conflict` |
| Stop + dispute | Claim | 7 | `review_required` / `conflict` |
| Acceptance + dispute | Offer, call, claim, answer | 6 | `review_required` / `conflict` |
| Identical file twice | All | 3 or 5 | `verified` with the original outcome |
| Changed acknowledgement anywhere, or wrong original code | — | — | Exit 1, empty stdout, expected diagnostic |

For stop + acceptance both released readers report `signaturesVerified=true`, `verified=false`, `signatures=7`, `distinctRecords=2`, `codeMatched=true` and `historyOnly=true`. A successful process exit means that the report was produced. The other fields remain `authorization="none"`, `inferenceChecked=false`, `executionStopped=null` and `costStopped=null`.

The local field `distinct_records` counts unique signed **payloads**, corresponding to the released field `signatures`. The released field `distinctRecords` counts distinct **histories**. The [comparison code](compare.py) makes this mapping explicit. The separate `references` array retains every signed payload identifier that we computed.

The [control breakdown](results/comparison.json) also recovers the original policy checks. Choosing only the first or only the last input on named pairs creates **14 mismatches out of 34** per standard capture. Each reader misses six conflicts and one changed-file case. Always returning acceptance creates 30 mismatches. Giving the same false authorization in both readers for one pair creates two. This tests the scoring policy using copies of the reports.

## Can the signed statements establish order?

The three exports contain 13 signed occurrences and eight distinct payloads. All are stamped `1798386604`. Stop and acceptance intersect only at `claim48`, whose reference is `3d248b258f88b8f6baf60428de57836edef427c35a918ceb69b251751323cfa0`.

We drew an edge from each referenced payload to the statement that names it. For stop + acceptance, **nine** orders respect all of those edges. Five place the acknowledgement before the acceptance and four place acceptance first. For example, the following two sequences both respect every signed reference.

```text
offer → call → claim → answer → stop intent → acknowledgement → acceptance
offer → call → claim → answer → acceptance → stop intent → acknowledgement
```

These are possible dependency orders. The counts do not express likelihood or observed history. No signed edge establishes precedence between the two terminal statements. The most useful addition to a shared reader case would be an explicit check that reversing the files preserves the evidence set and leaves terminal precedence unresolved. A separate authoritative event record would be needed to establish actual execution order.

The [order analysis](orders.py) enumerates permutations. [Verification](verify.py) counts the same orders by recursively extending eligible prefixes and checks the two witnesses. [All references and order examples](results/orders.json) are available as data.

## Replay

[All 32 cases](results/matrix.csv) use S for stop, A for acceptance, D for dispute and X for the published one-byte change to the synthetic acknowledgement signature. `wrong-` indicates a changed request code. The reference bytes for all inputs are pinned. This package does not contain the project's executable release.

From the unpacked review directory, Python 3.10+ and its standard library can check the recorded observations, the SHA-256 manifest, the original 34 cases, the extended 64 checks and the order counts.

```sh
python -B verify.py
```

For a fresh offline recomputation, first obtain the original [First Link MCP 1.3.0 ZIP](https://github.com/hdxdfff/agent-link-community/releases/download/first-link-mcp-v1.3.0/AgentLink-First-Link-MCP-1.3.0.zip). Keep it intact. Use Python 3.10+ with cryptography 41+ and Node.js 22.23+ on PATH, or supply `--node PATH_TO_NODE`. The first command below reads only the sample files from the ZIP. The second also runs the two hash-pinned release readers on those public files.

```sh
python -B verify.py --archive AgentLink-First-Link-MCP-1.3.0.zip
python -B verify.py --archive AgentLink-First-Link-MCP-1.3.0.zip --release-readers
```

To rescore the original project reports as data, download [ubuntu.json](https://raw.githubusercontent.com/hdxdfff/agent-link-community/d3dcc87243768661ea7330838d5ea21ed6758f56/first52/lab/request/runs/ubuntu.json) and [windows.json](https://raw.githubusercontent.com/hdxdfff/agent-link-community/d3dcc87243768661ea7330838d5ea21ed6758f56/first52/lab/request/runs/windows.json) without line-ending conversion. Then run `python -B verify.py --retained PATH_TO_RUNS`. The optional arguments can be combined. To use the project scorer directly, follow the [pinned lab instructions](https://github.com/hdxdfff/agent-link-community/tree/d67e0a9860a0620ffcb4191c1303a0fbedb2fabd/first52/lab/request) with [our fresh standard capture](results/local-release-windows.json).

## Provenance

- [Public request rules and fixtures](https://github.com/hdxdfff/agent-link-community/blob/71befdbfdb1c7f70abd25f85358c12a7ad8d9518/first52/REQUEST.md#portable-comparison-rules) at `71befdbfdb1c7f70abd25f85358c12a7ad8d9518`. The five sample files matched the release byte for byte.
- [Lab policy and scorer](https://github.com/hdxdfff/agent-link-community/tree/d67e0a9860a0620ffcb4191c1303a0fbedb2fabd/first52/lab/request) at `d67e0a9860a0620ffcb4191c1303a0fbedb2fabd`. [Retained reports](https://github.com/hdxdfff/agent-link-community/tree/d3dcc87243768661ea7330838d5ea21ed6758f56/first52/lab/request/runs) at `d3dcc87243768661ea7330838d5ea21ed6758f56` matched their published SHA-256 values and the later lab revision.
- [Release source](https://github.com/hdxdfff/agent-link-community/tree/baff335f3bf9e0acd171d5127758b9fa666c004d/first52) at `baff335f3bf9e0acd171d5127758b9fa666c004d`. ZIP size 71,127 bytes, SHA-256 `b4bf5dd32da914ccc5ed2dded42aac41ae01b868414f7762a8eadadb502604a8`.
- Windows 11 AMD64, Python 3.12.10, cryptography 51.0.1, Node.js v24.22.3. [Plan](PLAN.md) and [initial local record](results/FIRST.json) saved with [our readings](results/independent.json) before inspecting the upstream reader implementations, scorer and retained report contents. Independent results SHA-256 `c0f8e0f40fc2ae909e9b06bb08093dc84f06832360f419fb9e7e0c47e1f6c289`.
- [Pre-scoring record](results/SECOND.json) for the fresh standard capture, SHA-256 `65677e0e325ea17715163812fd618e8f599c7c87a54738c968c2428d0e3e2bcf`. [Official scorer outputs](results/upstream-scores.json) and [second capture with the extended matrix](results/local-extended.json), SHA-256 `549ab40886d467b125d11efaf9034bbb1198a9efa21fc04550e39a7637054362`. All timestamps refer to the local system clock. The files do not authenticate the operator or provide a trusted external timestamp.
