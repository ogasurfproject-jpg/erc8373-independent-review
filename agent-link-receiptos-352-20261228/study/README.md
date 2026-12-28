# Agent Link · What survives a conflict report?

Pavlo Tvardovskyi (@pipavlo82), with AI assistance · 28 December 2026 UTC  
[Offline report](report.html) · [Comparison table](results/matrix.csv) · [ReceiptOS results](results/receiptos.json) · [Prior independent study](https://github.com/pipavlo82/erc8373-independent-review/tree/4740b6163d9d15165c7150b23e51d4a2cba3a301/agent-link-probity-352-20261228)

**The conflict outcome is reproducible. Identifying what the caller signed requires more evidence.** A stop acknowledgement plus acceptance and a stop acknowledgement plus dispute produce the same entire report in each released reader. Six of seven distinct signed payload references match. The seventh is the caller’s decision.

The histories are synthetic alternatives for one request. Both reports say `review_required`, `conflict`, `signaturesVerified=true`, `verified=false` and `authorization=none`. Execution and billing remain unknown. Acknowledging a stop does not establish an actual stop. The review found no reason here to change the decision to request review. No live relay, runtime, payment or model output was evaluated.

## Reproduce the results

Extract the package, open `report.html` and expand any question. Each links to a matching pair of `request.json` and `bundle.json` files. For offline checks from this directory, run the following command with Python 3.11 or newer.

```sh
python -B verify.py
```

This verifies the file inventory, the three input digests, the PRF run, the comparison table, the optional index, report and captured packet bindings. The other engine outputs are inspected as data in this mode. A manifest provides local consistency. An independent copy of the archive digest is needed to authenticate a download.

For an actual engine rerun, choose a separate directory for the [public verifier](https://github.com/pipavlo82/receiptos-verify/tree/f39ac3b289be6baef1140c53976d525d8eb45c8c).

```sh
git -c core.autocrlf=false clone --no-checkout https://github.com/pipavlo82/receiptos-verify.git ../receiptos-verify
git -C ../receiptos-verify -c core.autocrlf=false checkout --detach f39ac3b289be6baef1140c53976d525d8eb45c8c
npm --prefix ../receiptos-verify ci --ignore-scripts --no-audit --no-fund
python -B verify.py --verifier ../receiptos-verify
```

The dependency setup requires network access or a local cache. The checks run locally. The test machine used Windows, Python 3.12, Node.js 22.15.0 and Bun 1.3.14. Keep `python`, `node` and `bun` on PATH. The pinned upstream launcher has a fixed Bun path on Windows. Linux uses Bun from PATH. The full check reruns TSEI, RVR, direct Semantic ABI, the v1 guarantee wrapper and four v2 packets including Crystal and their test signatures. The private hosting worker is outside this package. Its captured results are compared as data.

## Input boundary

The [Agent Link submission](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8136220489) and [prior public comparison](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8136878114) are the starting point. The three unchanged study results in `data/` come from [these pinned files](https://github.com/pipavlo82/erc8373-independent-review/tree/4740b6163d9d15165c7150b23e51d4a2cba3a301/agent-link-probity-352-20261228/study/results). Their hashes are in `code/model.py`. For the original signatures use that study’s `verify.py` with its original release archive and `--release-readers`. This extension does not redistribute the release archive. Its SHA-256 is `b4bf5dd32da914ccc5ed2dded42aac41ae01b868414f7762a8eadadb502604a8`.

The release rerun agreed on 32 cases per language. Twelve arrangements emitted reports. Twelve wrong-code controls and eight changed-acknowledgement controls per reader returned no report and were excluded from pair comparisons. Each comparison uses two of the twelve arrangements. The sample is neither blind nor a random survey. The new analysis was designed after observing the released behavior.

S means provider acknowledgement of a stop request, A means caller acceptance and D means caller dispute. SS, AA and DD repeat the same file. SA and AS reverse the same files. A common external comparison anchor comes from the signed call in this corpus. The stop-only exports contain no signed call record. Their `signed_call_ref` is null. No relay order is inferred.

## What the four packets measure

| Local v2 packet | Claim | Overall | RVR outcome | Replay | Semantic ABI |
|---|---|---|---|---|---|
| 01 | SA and SD have equal reports | VERIFIED | VERIFIED | REPRODUCED | COMPATIBLE |
| 02 | SA and SD have equal reference sets | CONTRADICTED | REFUTED | REPRODUCED | COMPATIBLE |
| 03 | SA and AS have equal reference sets | VERIFIED | VERIFIED | REPRODUCED | COMPATIBLE |
| 04 | Reuse the bundle from 01 for a different scope | CONTRADICTED | VERIFIED | REPRODUCED | CONTRADICTED |

In 02 the parties agree on the question. The answer is negative and replays exactly. In 04 the signed bundle is byte-identical to 01 and the request differs only in `scope`. Digest equality still holds. The scope mismatch prevents using a summary receipt to answer the reference question.

The generic v2 packets compare derived artifacts via `SHA256_EQUALS`. They use a fresh demonstration Ed25519 key with a public key fixed in the local test policy and synthetic time. That key authenticates the comparison envelope only. The original parties did not sign these envelopes. No private key is distributed. [Site metadata](https://re4ctor.com/api/site-source) identified website `b39f706aa6cdf1503169660266c0f5433e3a80e6` and verifier `f39ac3b289be6baef1140c53976d525d8eb45c8c`. The website verifier subtree and public tree matched `2ec67e1c046f079234c0c7fd2d1db15a567dcf04`. Four local worker results matched a clean public checkout. There was no HTTP verification submission or deployment. Source pins and captures are in [site.json](data/site.json) and [worker-check.json](results/worker-check.json).

## Three views of the same 66 pairs

| View | Equal | Different | Meaning |
|---|---:|---:|---|
| Full released report | 10 | 56 | Exact JSON value. Each reader also preserves byte equality within its own stdout format. |
| Signed reference set | 6 | 60 | Distinct sorted signed payload references, scoped by the signed call when present. |
| Typed observations | 6 | 60 | Distinct terminal statements and the signed call when present. |

SA/SD, SA/DS, AS/SD and AS/DS are the four ways the same report combines two distinct decisions. These are four orderings of one distinction. The six equal-set controls are three duplicates and three reversals. Both readers used the same fixtures and the tools share projections. Agreement across the tools is a consistency check.

- **PRF** ran the [general relation evaluator](https://github.com/pipavlo82/protected-relation-fixtures/tree/fac26d2e8346aeab08194343b78c345d235c6935) with typed, directed, set-collapsed relations limited to the supplied exports. Ignoring relation types collapses the caller distinction. A missing complete scope yields `UNVERIFIABLE`. The experimental ReceiptOS v1 wrapper consumes those findings as premises. The native v2 award-to-settlement profile does not apply to this task. Each packet leaves guarantees `NOT_REQUESTED`.
- **TSEI** ran the [v0 stability and coverage implementation](https://github.com/pipavlo82/crystal-receipt/tree/45b46bf7df3a60b32583291f577a36bf19d22f00/src/receiptos/challenge) separately. Four fields cover the normative view, fixed policy, allowed file layout and fixed comparison scope. A different scope triggers a violation. The site’s Crystal layer checks the integrity of the comparison envelope.
- **Semantic ABI** compared exact declarations directly for all 198 views. A claim of actual execution stopping fails against an acknowledgement. A missing evidence basis gives `INSUFFICIENT_EVIDENCE`. A different subject can pass the underlying type edge while the product refuses compatibility. In the four full packets the compared declarations concern the digest question, so 02 can be compatible and still have a false equality claim.
- **RVR** replayed a fresh judgment and a saved positive baseline for each view. All 198 fresh judgments reproduced, including 176 refutations. Against the positive baseline, 22 judgments reproduced and 176 diverged. Missing evidence yielded a reproducible `UNVERIFIABLE`. The profile digest is `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948`.

## Optional index, local proposal

Keep the original decision and retain the underlying records. A consumer needing exact identification can compute `referenceViewSha256` over the comparison’s versioned reference view, with sorted unique references, ASCII JSON, sorted object keys, compact separators and no trailing newline. The SHA-256 input is the full references object in [cases.json](results/cases.json). This construction uses the fixture’s restricted character set.

| Additional information | Distinct views | Distinct-input pairs still combined | Equivalent pairs split |
|---|---:|---:|---:|
| Released report alone | 5 | 4 | 0 |
| SHA-256 of that report | 5 | 4 | 0 |
| Report plus reference view digest | 6 | 0 | 0 |
| Report plus typed terminal observations | 6 | 0 | 0 |

The reference digest uses 32 raw bytes or 64 hex characters before framing. An index helps compare known sets. To interpret a decision, retrieve the records or provide the typed observations with evidence. No completeness, chronology or real-world effect follows from the digest. This local proposal makes no changes to Agent Link, RE4CTOR or the original review.

[Tool pins and licenses](data/tool-pins.json) · [Sidecar experiment](results/sidecar.json) · [Direct compatibility](results/abi.json) · [RVR results](results/rvr.json) · [TSEI results](results/tsei.json) · [PRF results](results/prf.json)
