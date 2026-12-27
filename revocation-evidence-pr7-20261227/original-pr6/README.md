# Whose key supports each revocation claim?

Independent review of [altrudev/revocation-evidence PR 6](https://github.com/altrudev/revocation-evidence/pull/6) · 26 December 2026 · [Public response](https://github.com/altrudev/revocation-evidence/pull/6#issuecomment-8105721594)

**Recommendation.** Require a trusted key for each role used to establish a claim. Accept an earlier trusted pin or an explicit verifier input. Preserve the observed events, signature results and trust decisions separately. A missing key calls for a trust source. A conflicting key calls for investigation.

On R0, removing just the principal pin left three signed phone refusals observable, including one on an open session. It removed the basis for attributing the signed statement to the principal. The phone log can still support a claim about its own decisions relative to the recorded event. It cannot identify who had authority to revoke access.

## What the unchanged PR returned

These are the nine actual Python command-line invocations. Each row summarizes the three findings in the order **issued / enforced / no later effect**. E means established, N means not established, C means contradicted.

| Fixed input | Sample witness key | No key supplied | Altru witness key |
|---|---|---|---|
| R0, signed and enforced | E / E / E | E / E / N | Refused, exit 2 |
| R5, later effect | E / E / C | E / E / C | Refused, exit 2 |
| Run C, no signed witness head | E / N / N | E / N / N | E / N / N |

The Altru key differs from the sample witness key. Without a signed head in run C, neither supplied key authenticates the snapshot. R5 row 4 still records an effect after revocation even with the key omitted. A reader refusal returns no claim statuses. See [native.csv](native.csv).

## Independent reading

A separate [Node.js reader](read-fixed.mjs) checked exact signed bytes and log links. It uses standard cryptographic libraries and does not import the upstream checker. Its scope is limited to these three unchanged examples. Source and expected results were visible during the review.

| Input | Phone | Principal | Gate | Witness head | Observations |
|---|---:|---:|---:|---:|---|
| R0 | 8 | 1 | 0 | 1 | 3 refused attempts, anchor row 3 |
| R5 | 8 | 1 | 0 | 1 | 3 refused attempts, later effect at row 4 |
| C | 7 | 1 | 11 | 0 | 2 blocked calls, no open-session test, anchor row 906 |

All 39 signatures verified. For R0 and R5 with the matching witness key, and run C without one, the independent reading agreed with all nine raw claim statuses. No chain lookup or live device access was used.

## Consumer policy experiment

[VK-1](POLICY.md) is a proposed policy. The PR only offers a witness-key option. The principal, phone and gate variations occur in the separate consumer comparison. For each fixture, each of three roles has a matching, missing or different verifier pin. That gives 27 combinations per fixture, 81 total, on three fixed records. Each fingerprint comes from a public test key at the parent commit. Earlier bytes simulate a configured role assignment. A deployment needs a genuinely trusted source for those assignments.

| Only change to R0's simulated trust inputs | What the consumer can still establish |
|---|---|
| All pins match | All three bounded claims under the fixture assumptions |
| Principal absent or different | Phone refusals and witness observation relative to the recorded event |
| Phone absent or different | None of the three complete claims has the required phone binding |
| Witness absent or different | Phone refusals and the signed statement remain checkable. The external time bound is unresolved |

In run C the gate signature check and the missing open-session observation are separate. Even with both relevant device keys pinned, claim 2 stays unresolved. The stricter time rule in VK-1 withholds the full issuance finding because the anchor lacks a trusted signed head. The PR reports issuance as established. VK-1 does not use the optional alternative timestamp evidence. It retains the positive statement-signature observation.

The separate consumer uses `NOT_ESTABLISHED` when trust is incomplete, preserving contrary observations in `later_effect_observed`. An explicit wrong witness key on the original CLI still refuses the input. Full rows are in [policy.csv](policy.csv) and [results.json](results.json). This comparison assumes the supplied agent mapping and sink declaration. It cannot establish completeness, independence of operators or real-world authority.

## Reproduction

The Git parent is `40c921886c76f158354b48ba2745f38e77661a27`. The head is `7078b16c9cdd5d6ff7a5191dcee42a563b101a79`. All three input trees match between these revisions, covering 30 files including metadata and published expectations. The [pin table](pins.json) records exact digests. The upstream source is available under its own MIT license.

Use Python 3.12 and Node.js 20 or 22 in a clean environment. The following commands use a POSIX shell from the extracted review directory. Inspect the pinned source before executing it. The first setup steps require network access. The comparison itself runs offline.

```sh
git init upstream
git -C upstream config core.autocrlf false
git -C upstream fetch --no-tags --depth=2 https://github.com/altrudev/revocation-evidence.git 7078b16c9cdd5d6ff7a5191dcee42a563b101a79
git -C upstream checkout --detach 7078b16c9cdd5d6ff7a5191dcee42a563b101a79
python3 -m venv .venv
.venv/bin/python -m pip install cryptography==51.0.1
.venv/bin/python -I -B -X utf8 replay.py upstream
```

The script checks the input pins before and after execution and compares the output byte for byte with `results.json`. On Windows use `.venv\Scripts\python.exe`. For an additional independent CLI replay, use the same interpreter and run `check.py`, then `-m unittest discover -v` from the repository root and from `umbrella/`.

Result SHA-256 — `39c6b77831979a6b5a12e76ed851b21f65e4fbc9b41e68d7c560b8876b05618d`. Windows and both Ubuntu environments reproduced these bytes.

## Upstream tests and portability

| Environment | Cases | Core | Umbrella | Key tests within Umbrella |
|---|---:|---:|---|---:|
| Ubuntu on WSL2, Python 3.12.3, cryptography 51.0.1 | 35/35 | 19/19 | 106/106 | 10/10 |
| Ubuntu on WSL2, Python 3.12.3, cryptography 41.0.7 | 35/35 | 19/19 | 1 error in 106 | 10/10 |
| Windows, Python 3.12.10, cryptography 51.0.1 | 35/35 | 19/19 | 1 affected method in 106 | 10/10 |
| Windows, test-only LF restoration control | — | — | 106/106 | 10/10 |

- On Windows [test_names.py line 123](https://github.com/altrudev/revocation-evidence/blob/7078b16c9cdd5d6ff7a5191dcee42a563b101a79/umbrella/test_names.py#L112-L125) restored a seven-line LF log with CRLF. The second receipt references the original first line. The same method reported 15 subtest failures and one final error. In a disposable copy, changing only `p.write_text(before)` to `p.write_bytes(before.encode("utf-8"))` preserved these LF fixtures. A general fix should save and restore the original bytes.
- With cryptography 41.0.7, one key-parsing test raised `ValueError` instead of the expected `Refused`. Both test files are unchanged relative to the parent. These are environment observations. No PR regression was established.

[Local test observations](test-observations.json) include log hashes. Checks ran on one physical host. No new signatures were produced by the independent reader, no changes were made to the upstream repository files, and the public response was a comment only.
