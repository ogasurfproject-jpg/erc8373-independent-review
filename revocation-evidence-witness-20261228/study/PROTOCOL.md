# Scope and decision rules

Local experiment dated 28 December 2026 UTC. This plan was written after inspecting the PR, the sample data and the earlier 81-row comparison, before running the expanded matrix. It is an open regression study. The local timestamp is not a public commitment.

## Question

When a supplied witness key fails to verify a signed log head, which observations could a reviewer retain without treating that witness as trusted? The baseline is the unmodified reader at `704ac723bf70d4e024a52ef30d9a47839d412f74`. The same reader blob appears at the merge of PR 8. The diagnostic trial is separate from both the upstream verdict and the earlier VK-1 policy.

## Pairs

Hold the bytes in each folder fixed. Use five signed-head samples (R0, R1, R1b, R4, R5) and the three published runs without a signed head (A, B, C). Cross matching, omitted and different public keys for the principal and the phone, and for the gate only in C. In each group send three independent CLI requests changing only the witness key. For the signed samples the alternatives are the matching sample key, no key and a different well-formed public key. For unsigned runs the same two keys serve as unrelated controls. Neither can authenticate an absent head.

This gives 45 signed-head and 45 unsigned-head groups, each containing three requests. Record the raw CLI exit, its findings or refusal and the status of the witness time bound. Compare the original subset against the public PR 8 matrix. Do not attribute any verdict to a refused request.

## Decision rules for the separate diagnostic experiment

1. Preserve the reader's refusal and nonzero exit. Never turn a refused request into a successful report. Keep the proposed diagnostics in a different object with no authority to accept a claim.
2. A failed signature check alone cannot distinguish a key disagreement from inconsistent data. Label a conflict only when the configured key is well formed, differs from the bundled public key, verification under the configured key fails, verification under the bundled key succeeds and the signed head covers the checked snapshot. The bundled key can show internal consistency only. A missing key, a malformed input, a mismatched snapshot and a conflict are different observations.
3. Use a separate Node.js implementation to inspect the five fixed samples. Record the signature and receipt binding for the statement, without asserting an independently witnessed time. Count phone refusals only under a matching phone key, with their order and session type. These observations have the scope of the supplied phone log.
4. Keep R5's contrary row visible with its untrusted source. A row ordered after an anchor in a disputed witness log cannot, on that basis alone, establish when the revocation was signed. Silence in R0 cannot establish absence of effects.
5. As a separate dependency check, use the public claim evaluator on a copy of the omitted-key derived input with the witness time bound removed. Keep every other field fixed. Compare the three claim results and reasons to the omitted-key comparison. This is a counterfactual on evidence dependencies, never a fallback reading of the refused input.
6. Run negative controls on temporary copies only. Separate the effect of a different supplied key from a missing bundled key, a signature for a different body, a head for a different snapshot, a malformed key or missing material. No alternate trust root is accepted.

## Limits

The two supplied witness keys are published test inputs. The exercise measures the behavior of the reader and the support for limited diagnostics on these inputs. It cannot establish which key belongs to a real witness, real signing time, whether a log is complete, or who controls a device. No network, signing operation or private key is needed for the comparison once the checkout and dependencies are available.
