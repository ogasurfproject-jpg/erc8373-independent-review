# Revocation evidence under different verifier keys

Pavlo Tvardovskyi ([@pipavlo82](https://github.com/pipavlo82)) · 27 December 2026 UTC  
[Original review in #6](https://github.com/altrudev/revocation-evidence/pull/6#issuecomment-8105721594) · [Request for the reader](https://github.com/altrudev/revocation-evidence/pull/6#issuecomment-8109011142) · [Follow-up in #7](https://github.com/altrudev/revocation-evidence/pull/7#issuecomment-8109164781)

**All 81 CLI runs behaved as expected under the rules in [PR 7](https://github.com/altrudev/revocation-evidence/pull/7).** The reader returned 36 reports and refused 45 inputs with conflicting log keys. The Windows export fix preserved every byte of the run B receipt log.

## What to reuse

- [Node.js reader](original-pr6/read-fixed.mjs) and [required pin table](original-pr6/pins.json). Keep them together. Node uses its built-in cryptographic library. It reads three fixed examples and verifies 39 signatures across them.
- [Original 81 configurations](original-pr6/policy.csv), [VK-1 policy](original-pr6/POLICY.md) and [generator](original-pr6/replay.py). The original [PR 6 review](original-pr6/README.md) stays intact. It ran nine native CLI trials and simulated the 81 verifier configurations separately.
- [PR 7 adapter](compare_pr7.py) and [side-by-side CSV](pr7.csv). The adapter passes all 81 configurations to the actual PR 7 command line and checks the results against the stated key rules and the Node observations.
- [Export and published-output check](export_check.py) and [Windows results](windows.json).

## Which claims depend on each key?

| Claim | Verifier keys for these fixtures | What the check showed |
|---|---|---|
| 1. Who issued the revocation | Principal and phone | A missing principal key and a conflicting one both leave attribution open. They produce different findings. Neither removes the phone's refusals. |
| 2. Whether revocation was enforced | Phone, plus gate for C | Two blocked calls in C leave the open-session case untested even when both keys match. |
| 3. Whether any effect occurred later | Phone and witness | The phone supplies the reference time and receipt hash. The witness covers the observation log. An observed later effect in R5 still contradicts this claim when keys are absent. |

Each fixture uses three roles with matching, missing or different test keys. R0 and R5 use the witness as the third role. C uses the gate because its witness snapshot lacks a signed head. The 30 pinned fixture files were identical across both revisions. The verifier key files come from public fixtures and simulate prior configuration. They establish no external authority.

| Fixture | CLI runs | Reports | Refusals | Reports identical to VK-1 on all three statuses |
|---|---:|---:|---:|---:|
| R0 | 27 | 12 | 15 | 11 |
| R5 | 27 | 12 | 15 | 3 |
| C | 27 | 12 | 15 | 10 |
| **Total** | **81** | **36** | **45** | **24** |

A refusal exits with code 2 before any claim verdict. The first reported conflict involved the phone in 27 cases, the witness in 12 and the gate in 6. Several keys can differ in one configuration. Empty PR 7 verdict cells denote a refusal.

**Why 12 reports differ from VK-1.** Four issuance results differ because PR 7 separates attribution from time evidence. VK-1 additionally requires a trusted signed witness head for full issuance. Nine R5 results differ because PR 7 reports the later effect as `CONTRADICTED` even when trust inputs are missing. VK-1 retains the observation in `later_effect_observed` and withholds reliance on the full claim. One R5 report has both differences. These are 13 differing fields across 12 reports. Enforcement agrees across all 36 reports.

For C, row 906 links the signed revocation receipt to a witness snapshot. No signed head covers that row. No independent Bitcoin chain check was made. Neither an anchor nor the stated time proves the actual instant of signing.

## Native Windows checks

Windows x64, Python 3.12.10, cryptography 51.0.1, Node.js 22.15.0. A fresh clone with `core.autocrlf=true` kept LF for the receipt logs through `.gitattributes`. Both that clone and a separate checkout with conversion off passed 35/35 cases, 19/19 core tests and 118/118 Umbrella tests. No tests were skipped. Both checkouts ran on one host.

The export test reconstructs an app-format bundle from public run B. It calls the real unpackers without mocking the filesystem.

| Version | Receipt log | CRLF lines | Reader |
|---|---:|---:|---|
| Original input | 31,668 bytes | 0 | 14 receipts |
| PR 6 | 31,682 bytes | 14 | Refused at receipt 2 |
| PR 7 | 31,668 bytes | 0 | Exact byte match. Enforcement established with the phone key supplied. |

For A, B and C, both the configured-key and no-key reports matched the six published JSON files in full after normalizing stdout line endings to LF. Receipt bytes were compared directly.

## Replay

Use a clean Python environment with `cryptography==51.0.1`, Node.js 22 and Git. Run these commands from this directory. The fetches require network access. Inspect both revisions before running their code. The checks themselves work offline.

```sh
git init pr6
git -C pr6 config core.autocrlf false
git -C pr6 fetch --no-tags --depth=2 https://github.com/altrudev/revocation-evidence.git 7078b16c9cdd5d6ff7a5191dcee42a563b101a79
git -C pr6 checkout --detach 7078b16c9cdd5d6ff7a5191dcee42a563b101a79
git init pr7
git -C pr7 config core.autocrlf true
git -C pr7 fetch --no-tags --depth=2 https://github.com/altrudev/revocation-evidence.git eeecc4f236c5cf2ff3a937a87762daec5394a6ee
git -C pr7 checkout --detach eeecc4f236c5cf2ff3a937a87762daec5394a6ee

node original-pr6/read-fixed.mjs pr7
python -I -B -X utf8 original-pr6/replay.py pr6
python -I -B -X utf8 compare_pr7.py pr7
python -I -B -X utf8 export_check.py pr6 pr7
```

The first Python command verifies the frozen PR 6 results. The next verifies the complete PR 7 CSV byte for byte. On systems with native LF output, both unpackers should preserve the log. The Windows result above is platform-specific. To run upstream's checks, use `python -I check.py` and `python -I -m unittest discover -v` from the PR 7 checkout, then the unittest command again from its `umbrella` directory.

This was an open comparison. The PR text, code and published expectations were available. The Node reader is specific to the pinned fixtures. These tests do not measure production key distribution, device identity, log completeness or operator independence. No live device, private key or upstream source tree is included.
