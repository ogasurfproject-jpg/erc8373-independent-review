# What survives a witness key conflict?

Pavlo Tvardovskyi · 28 December 2026 UTC · [Question on PR 8](https://github.com/altrudev/revocation-evidence/pull/8#issuecomment-8134286553) · [Source at 704ac723](https://github.com/altrudev/revocation-evidence/tree/704ac723bf70d4e024a52ef30d9a47839d412f74)

[Full study](study/README.md) · [270 CLI requests](study/results/matrix.csv) · [45 time comparisons](study/results/dependence.csv) · [24 controls](study/results/controls.json) · [Download replay ZIP](Val-Witness-Comparison-20261228-EN.zip?raw=true) · [SHA-256](Val-Witness-Comparison-20261228-EN.zip.sha256)

**Keep exit 2. Give reviewers an optional diagnostic outside the claim results.** A disputed witness clock can still leave useful evidence in the phone log. In 15 of the 45 refusals, the phone key matched and the signed log showed denials for both new and open sessions. These were five sample logs under three principal key settings each.

## The same R5 records under four conditions

The principal and phone keys match in every row. The first three rows are observations from the unchanged reader. The last is a separate evaluation on a copy of the second row’s input.

| Witness input | Revocation issued | Revocation enforced | No later effect |
|---|---|---|---|
| Matching key | Established | Established | Contradicted |
| Omitted key | Established | Established | Contradicted |
| Different key, exit 2 | No result | No result | No result |
| Model with the time bound removed | Not established | Established | Not established |

On a different key the reader refuses the **whole folder**, returning no individual verdicts. Simply omitting the key still leaves row 3 as a bound on signing time. Removing that bound leaves the effect at row 4 visible, with its ordering relative to signing unresolved. Across 45 comparisons the enforcement status and reasons stayed unchanged.

## Which failures qualify for diagnostics?

Ten copy controls produced the same signature error. Only two met all three conditions for reporting a key disagreement.

1. The supplied public key and bundled public key are well formed and differ.
2. The head fails to verify with the supplied key and verifies with the bundled one.
3. The signed head covers the sample snapshot.

This establishes internal consistency only. The bundled key grants no authority. The [diagnostics](study/results/diagnostics.json) are a research prototype. The upstream CLI was unchanged.

## Explore and reproduce

Download the ZIP, extract it and open `report.html` locally. It works offline and lets you inspect all 45 combinations on the five signed-head samples. See the [replay instructions](study/README.md#replay) to recompute all seven result files. The archive and the `study/` directory contain the same 28 files.

The 270 requests cover eight published folders. They yielded 225 reports and 45 refusals. All 81 overlapping rows matched the [prior PR 8 comparison](https://github.com/pipavlo82/erc8373-independent-review/tree/03c73a02912115ac24c81b7e6e69f6dd89b6efaa/revocation-evidence-pr8-20261227). This comparison tests fixed inputs. It cannot establish real key ownership, log completeness or clock accuracy.
