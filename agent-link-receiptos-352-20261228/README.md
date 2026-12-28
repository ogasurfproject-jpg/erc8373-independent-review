# Agent Link · Can a conflict report identify the caller’s decision?

Pavlo Tvardovskyi (@pipavlo82) with AI assistance · 28 December 2026 UTC · [Probity Open Evidence Lab #352](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8136220489) · [Earlier ordering study](https://github.com/pipavlo82/erc8373-independent-review/tree/4740b6163d9d15165c7150b23e51d4a2cba3a301/agent-link-probity-352-20261228)

**Replacing acceptance with a dispute changes one of seven signed payload references. Each released reader returns a byte-identical conflict report for the two histories.** The report correctly asks for review. A reviewer needs the underlying records to tell which decision the caller signed.

[Download the replay ZIP](Agent-Link-ReceiptOS-20261228-EN.zip?raw=true) · [ZIP SHA-256](Agent-Link-ReceiptOS-20261228-EN.zip.sha256) · [Study and methods](study/README.md) · [66 pairs × 3 views](study/results/matrix.csv) · [Four ReceiptOS packets](study/packets) · [Results](study/results/receiptos.json)

## A small regression for a shared reader

Hold the provider’s stop acknowledgement fixed. Compare one copy with the caller’s acceptance and another with the caller’s dispute. Then reverse the two files in each comparison.

| Inputs | Released report | Reference view SHA-256, first 16 hex digits |
|---|---|---|
| Stop acknowledgement + acceptance, either order | `review_required / conflict` | `8e9ebbf6b8d10be1` |
| Stop acknowledgement + dispute, either order | `review_required / conflict` | `3334d9976e72562f` |

Retain the original report and compare the sorted, distinct signed payload references alongside it. Reversing the files must preserve that set. Replacing the caller decision must change it. Neither a stop acknowledgement nor this comparison establishes that execution or billing stopped.

The [optional index](study/results/sidecar.json) uses SHA-256 over the [versioned reference view](study/results/cases.json). The index separates the two decisions in all four cross-comparisons of file order. All six equivalent pairs in the fixture set stay equivalent. A digest of the released report alone leaves the distinction unresolved. These are controlled comparisons of synthetic alternatives for one request.

## Replay

Extract the ZIP and open `report.html` offline, or use the `study` directory in this checkout. Run `python -B verify.py` to check the saved results and rerun the Python analyses. Follow the [full engine instructions](study/README.md#reproduce-the-results) to run the [pinned public verifier](https://github.com/pipavlo82/receiptos-verify/tree/f39ac3b289be6baef1140c53976d525d8eb45c8c).

The direct PRF and TSEI comparisons use the same three views as Semantic ABI and RVR. The four generic ReceiptOS packets check digest claims on derived artifacts. They carry a demonstration signature. The [first study](https://github.com/pipavlo82/erc8373-independent-review/tree/4740b6163d9d15165c7150b23e51d4a2cba3a301/agent-link-probity-352-20261228/study) covers the original signatures. All new runs were local. The optional index is a review proposal.

The original study materials in this directory follow the repository’s CC0 dedication. The pinned [PRF](study/tools/prf/LICENSE) and [Crystal Receipt](study/tools/cr/LICENSE) sources retain their respective MIT and Apache-2.0 licenses. [Source revisions and file digests](study/data/tool-pins.json).
