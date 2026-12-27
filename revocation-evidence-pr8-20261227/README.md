# Revocation evidence when verifier keys disagree

Pavlo Tvardovskyi ([@pipavlo82](https://github.com/pipavlo82)) · 27 December 2026 UTC

[PR 8 at 2ebad880](https://github.com/altrudev/revocation-evidence/commit/2ebad88094c52851d74960be2e2fa49afaa13445) · [PR 7 reference](https://github.com/pipavlo82/erc8373-independent-review/tree/4aef20e5348e180c0be52735948577606743554e/revocation-evidence-pr7-20261227) · [All 81 comparisons](pr8.csv) · [Windows tests](windows-tests.json) · [Replay script](compare_pr8.py)

**PR 8 returned a report in 27 cases where PR 7 refused the whole input.** Six of those reports retained evidence of an effect after revocation in R5. All 36 cases with reports from both versions agreed on the three claim statuses. The two PRs start from the same base, `1959dd722b790499eba2e13afa6ffc57ae003bac`.

| Fixed input | Both report the same three statuses | Only PR 8 reports | Both refuse | Total |
|---|---:|---:|---:|---:|
| R0, enforced revocation | 12 | 6 | 9 | 27 |
| R5, later effect | 12 | 6 | 9 | 27 |
| Run C, gate decisions | 12 | 15 | 0 | 27 |
| **Total** | **36** | **27** | **18** | **81** |

PR 8 returned 63 reports and 18 refusals. The 18 refusals all involve a different witness key on a signed head. When multiple keys disagree, the first reported reason can change. Agreement above concerns claim statuses when both readers returned a report. A blank status in the [CSV](pr8.csv) means that the reader stopped before judging any claim.

## Two rows worth inspecting

- **Run C, different gate key only.** The phone and principal keys match. Claim 1 remains `ESTABLISHED`. Claim 2 lists both `gate_key_conflict` and `open_session_not_tested`. A conflict at the gate leaves the signed statement assessable. Witness row 906 has no coverage from a checked signed head.
- **R5, different phone key only.** Claims 1 and 2 are `NOT_ESTABLISHED`. Claim 3 remains `CONTRADICTED` with both `effect_after_revocation` and `phone_key_conflict`. Preserve both findings. The record contains a contrary observation, and the configured key does not authenticate that phone log.

Requiring the phone key for a positive claim 3 makes sense. The phone supplies the time T and the referenced receipt hash. The witness supplies a separate observation log. An unresolved key must remain visible alongside any recorded contradiction.

## Independent checks and scope

The [original Node.js reader](https://github.com/pipavlo82/erc8373-independent-review/blob/4aef20e5348e180c0be52735948577606743554e/revocation-evidence-pr7-20261227/original-pr6/read-fixed.mjs) verified 39 signatures across the three fixtures. All 30 fixture files matched their pins. The matrix varies three verifier inputs per fixture, each matching, missing or different. R0 and R5 use principal, phone and witness. Run C uses principal, phone and gate. These test keys simulate configured trust. No private keys or live services are needed.

The [included PR 7 archive](baseline/val-pr7-cross-check.zip) retains the published SHA-256 `7bfbacd0a71a61ee21dab993d3677b5a60c51558a9eb7e3a55c78e843153df02`. The runner checks it before extracting it. It reuses the same key selection and CLI invocation helpers, then derives PR 8 expectations separately from the fixed observations. It invokes PR 8 for every configuration and compares the results with the frozen PR 7 CLI columns at `eeecc4f236c5cf2ff3a937a87762daec5394a6ee`. VK-1 is a separate consumer policy. It does not supply the PR 8 verdicts.

On native Windows x64 with `core.autocrlf=true`, 35/35 examples, 19/19 core tests and 124/124 Umbrella tests passed with zero skips. For A, B and C, all three configured-key results matched the published `expected.json` files. With no supplied keys, all nine claim statuses were `NOT_ESTABLISHED`. The [control results](controls.json) also record a reconstructed run B export through the real unpacker. It preserved the 31,668-byte receipt log, the 178,090-byte witness snapshot and both public-key files byte for byte.

This was an open comparison on one host. It does not establish who controls the keys, log completeness, the true signing time or Bitcoin chain membership. The independent reader covers only the pinned examples.

## Replay

Use Git, Python 3.12 with `cryptography==51.0.1` and Node.js 22. The recorded environment used Python 3.12.10 and Node.js 22.15.0. Run from this package. Fetching the source requires network access. Inspect the source before running it.

```sh
git init pr8
git -C pr8 config core.autocrlf true
git -C pr8 fetch --depth=2 --no-tags https://github.com/altrudev/revocation-evidence.git 2ebad88094c52851d74960be2e2fa49afaa13445
git -C pr8 checkout --detach 2ebad88094c52851d74960be2e2fa49afaa13445
```

One offline command verifies the matrix, the six A/B/C controls and the export.

```sh
python -I -B -X utf8 compare_pr8.py pr8
```

To repeat the upstream suites, run `python -I check.py` and `python -I -m unittest discover -v` from the checkout, then repeat the unittest command in `umbrella`. Runtime-dependent log hashes are recorded separately from the deterministic comparison outputs.
