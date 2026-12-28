# When the witness key disagrees

Pavlo Tvardovskyi · 28 December 2026 UTC · Local experiment on [revocation-evidence at 704ac723](https://github.com/altrudev/revocation-evidence/tree/704ac723bf70d4e024a52ef30d9a47839d412f74)

[Interactive comparison](report.html) · [Plan](PROTOCOL.md) · [All 270 requests](results/matrix.csv) · [Controls](results/controls.json) · [Machine summary](results/summary.json)

**Keep exit 2 and the existing refusal. Offer a separate, optional diagnostic for each claim.** A reviewer can still learn what the phone recorded. A consumer must never mistake the disputed witness clock for evidence of signing time.

[Val’s question on PR 8](https://github.com/altrudev/revocation-evidence/pull/8#issuecomment-8134286553) follows a case in which a phone key disagreed but an effect was still visible in a separately checked witness log. Changing the witness key affects the very log used to place that effect in time. R5 shows why the two cases need different treatment.

## R5 makes the distinction visible

With matching principal and phone keys, the witness snapshot lists the revocation receipt at row 3 and an effect at row 4, 65 seconds later by its own clock. The following rows all use the same recorded events.

| Witness input | Revocation issued | Revocation enforced | No later effect |
|---|---|---|---|
| Matching key, CLI exit 0 | ESTABLISHED | ESTABLISHED | CONTRADICTED |
| Key omitted, CLI exit 0 | ESTABLISHED | ESTABLISHED | CONTRADICTED |
| Different key, CLI exit 2 | No result | No result | No result |
| Omitted-key copy with time bound removed, evaluator only | NOT_ESTABLISHED | ESTABLISHED | NOT_ESTABLISHED |

The fourth row is a controlled change to the **omitted-key** comparison. No claim results are assigned to a refused request. The reason for the last cell includes `effect_not_orderable`. The snapshot still contains row 4. We can describe that row and say which clock puts it later. Its ordering relative to actual signing is unresolved.

For comparison, on R5 with a different **phone** key and the matching **witness** key, the CLI still gives claim 3 `CONTRADICTED` with both `effect_after_revocation` and `phone_key_conflict`. The extra key check does not erase the finding.

## What to retain when the witness key conflicts

| Claim | A useful observation | Limit |
|---|---|---|
| 1 · Issuance | With both principal and phone keys matched, check the statement, signer and receipt binding. Keep specific objections visible. | A valid signature alone gives no independently checked upper bound on signing time. |
| 2 · Enforcement | With a matching phone key, show the signed denials after the stated revocation in the phone log. Entries 6 and 7 concern new attempts. Entry 8 concerns an already open session. | This covers the recorded attempts only. The five signed-head samples have no gate. A gate decision would require its own evidence. |
| 3 · Effects | Show any relevant row with its source marked `untrusted_snapshot`. | No absence claim follows from silence. No ordering relative to signing follows from this disputed clock alone. |

The [proposed diagnostics](results/diagnostics.json) are a separate local output. Each preserves `REFUSED`, exit 2 and `trusted_witness_time=false`. There is no claim `result` or `status` field. The existing CLI response stays unchanged. A null observation means that the required keys did not match or were missing. It does not establish that the underlying event was absent.

For this study `KEY_CONFLICT` means that two well-formed keys differ, the supplied key fails to verify the head, the bundled key verifies it, and the head covers the exact sample snapshot. It describes disagreement between inputs. It cannot identify the correct key or establish that the bundled key belongs to the witness. The prototype never uses it as a replacement trust root.

## What was measured

**Eight unchanged folders, 90 groups, 270 separate CLI processes.** Each group holds the folder, principal, phone and any gate key fixed. Only the witness option changes. The [source inventory](results/provenance.json) records all 131 tracked file hashes and the decoded test key fingerprints.

| Group | Groups | Sample key | Omitted | Other key |
|---|---:|---:|---:|---:|
| Five signed-head samples R0, R1, R1b, R4 and R5 | 45 | 45 reports | 45 reports | 45 refusals |
| Runs A, B and C without a signed head | 45 | 45 reports | 45 reports | 45 reports |

The CLI returned 225 reports and 45 refusals. Exit 0 means the reader returned a report. The claims in it can still fail. Across all 45 unsigned-head groups the full parsed outputs were identical within each group. C is the only run here with a gate. Neither witness key can authenticate an absent head.

The [previous PR 8 comparison](https://github.com/pipavlo82/erc8373-independent-review/blob/03c73a02912115ac24c81b7e6e69f6dd89b6efaa/revocation-evidence-pr8-20261227/pr8.csv) agrees on all 81 overlapping rows. The comparison checks exits, 63 sets of statuses, reasons, anchor rows and coverage, and 18 refusal classifications.

**Separate Node.js observations.** The [independent reader](observe.mjs) checked the five fixed samples using Node crypto, without importing the upstream evaluator. It verified 40 signed phone receipts, four passkey signatures and five signed heads under the sample keys. Signature validity and entitlement to sign are separate checks. Of 45 refusals, 15 had matching phone keys, covering five logs under three principal choices each. Five had both matching phone and principal keys. R0 and R5 bound the statement to the receipt. R1 had an unsigned statement, R1b a different signer and R4 an inconsistent stated time. See the [15 sample observations](results/observations.json).

**Dependency check.** The [reader](https://github.com/altrudev/revocation-evidence/blob/704ac723bf70d4e024a52ef30d9a47839d412f74/umbrella/read_umbrella.py#L507-L533) derives `time_witnessed` from an anchor even when that anchor is outside a checked head. Omitting the key therefore leaves the recorded time bound in all 45 sample reports. Comparing matching and omitted keys, claims 1 and 2 kept identical results, while 12 claim 3 statuses changed. All nine R5 key combinations still had a contradiction with the key omitted.

We then set `time_witnessed=false` and removed `witnessed_at` in 45 copies of the omitted-key inputs. Every log row and every other field stayed fixed. The results agreed with upstream [assess](https://github.com/altrudev/revocation-evidence/blob/704ac723bf70d4e024a52ef30d9a47839d412f74/check.py#L93-L230) and [hold_back](https://github.com/altrudev/revocation-evidence/blob/704ac723bf70d4e024a52ef30d9a47839d412f74/umbrella/read_umbrella.py#L120-L140) before and after the change, across 90 evaluations.

| In the [45 comparisons](results/dependence.csv) | Changed status | Changed reasons |
|---|---:|---:|
| Issuance | 2 | 36 |
| Enforcement | 0 | 0 |
| No later effect | 9 | 45 |

The two issuance changes were R0 and R5 with both other keys matching. The nine effect changes were the nine key settings for a single R5 snapshot. These are repeated comparisons on fixed fixtures, so the counts tell us about dependencies. They do not estimate population frequencies.

**24 additional controls** used temporary copies of R0 and R5. Sixteen were refused. Ten printed the same witness signature error. Only two of those ten qualified for the proposed key conflict diagnostic. Two lacked the bundled key, four carried a signature for a different body, and two carried a signed head for another snapshot with an unrelated supplied key. None of those eight produced the diagnostic. The controls also include a malformed key, a missing head, and a supplied key which verifies despite a different bundled key. The [complete control records](results/controls.json) separate CLI outcomes from diagnostic classifications.

## Replay

This is an open comparison using already published examples. The [plan](PROTOCOL.md) predates the expanded matrix. No upstream code was changed. After acquiring the public checkout and dependencies, the comparison runs offline. It uses public keys only. The original environment was Windows x64, CPython 3.12.10, cryptography 51.0.1, Node.js 22.15.0 and Git. Use a fresh Python environment with these versions. Run from the unpacked package directory.

```sh
python -m pip install cryptography==51.0.1
git clone --no-checkout -c core.autocrlf=false https://github.com/altrudev/revocation-evidence.git ../witness-source
git -C ../witness-source checkout --detach 704ac723bf70d4e024a52ef30d9a47839d412f74
python -B -X utf8 replay.py ../witness-source
```

The replay checks the local manifest and the pinned Git tree, runs 28 tests of this package and the Node checks, then recomputes all seven result files and compares their bytes. It never rewrites the reference files. The source checks include actual working file bytes, so use an LF checkout. The included [SHA-256 manifest](SHA256SUMS) supports integrity checks against a known copy. It does not authenticate the publisher.

The reference commit is `704ac723bf70d4e024a52ef30d9a47839d412f74` with tree `ae272a7fd9bd3d90b1e85ea868590fccba30c244`. The reader blob `6726cf4bff3f7712b3905c308411551d56d0eacd` is identical at the [PR 8 merge](https://github.com/altrudev/revocation-evidence/commit/ee1c0286a02387a6de4d8585041cd3717263fc99).

To keep the complete parsed CLI capture separately, run `python -B matrix.py ../witness-source ../capture.json` with a new destination. The final column of each matrix row is the SHA-256 of the parsed `{exit,body}` record encoded by Python JSON with sorted keys, escaped non-ASCII characters, compact separators and no trailing newline. A blank claim cell on exit 2 records the absence of a verdict. An empty findings field on a reported claim means the reader gave no reasons.

The upstream suites also passed separately on this checkout. Logs record [35 examples](upstream-tests/cases.txt), [19 core tests](upstream-tests/core.txt) and [124 Umbrella tests](upstream-tests/umbrella.txt). To repeat those three checks, run the following commands from the checkout root.

```sh
python -IB -X utf8 check.py
python -IB -X utf8 -m unittest discover -v
cd umbrella
python -IB -X utf8 -m unittest discover -v
```

## Scope

This experiment can be repeated using the pinned public files. The five samples use software keys and synthetic witness rows. The three other runs are upstream records. No live phone, gate or witness server was tested. The separate Node reader handles these fixed samples and controls only. It assumes their documented formats, complete sample heads, test key assignments and session labels. It is unsuitable for authenticating arbitrary submissions. The study does not establish ownership of any real key, the accuracy of a device clock, independence of the parties or completeness of an operator’s log.
