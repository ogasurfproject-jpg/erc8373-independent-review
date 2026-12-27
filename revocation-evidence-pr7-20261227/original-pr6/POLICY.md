# Review policy VK-1

Scope covers three fixed examples from altrudev/revocation-evidence PR 6.
The source and published expectations were visible before testing.
This is an open reproduction and a proposed acceptance policy.

## Controlled inputs

Use SHA-256 over the decoded public key under its exact role and fixture.
The fingerprints in pins.json were captured from the parent commit
40c921886c76f158354b48ba2745f38e77661a27. The 30 fixture files are unchanged at
the PR head. Simulate prior role assignments with this table. An earlier commit or
a separate file alone cannot establish real-world authority.

- MATCH represents a configured role-specific test key.
- MISSING represents no configured key for that role.
- DIFFERENT represents a different valid key of the same kind in the configuration.

Vary one role at a time and enumerate all combinations of the three states.
Keep every fixture byte fixed. R0 and R5 use phone, principal and witness.
Run C uses phone, principal and gate. Its snapshot has no signed head.

## Record three distinct things

1. Keep the reader's decision on the evidence. A refusal stops that evaluation.
2. Independently verify each signed object and its binding. Compare its key with
   the configured role. Missing trust leaves attribution open. A different
   configured key is a conflict requiring investigation. Neither condition
   establishes that a real-world event did or did not happen.
3. Report whether this consumer can rely on each claim with those key bindings.
   Keep contrary observations and gaps visible. Never upgrade them.

## Claim dependencies for these examples

- Issuance has two parts. A principal-signed statement bound to the phone receipt
  needs both the principal and phone. Witnessed time also needs a trusted witness
  head covering the exact anchor. An anchor bounds existence of the signed bytes.
  It cannot certify the asserted event time. This policy does not use alternative
  timestamp services.
- Observed enforcement is relative to the phone's recorded revocation. It needs
  the phone, plus the gate when the gate makes decisions. A principal mismatch
  leaves those observations intact. An untested open session remains untested.
- No subsequent effect needs the revocation reference and a trusted witness head
  covering the period. Preserve an observed later effect even when attribution is
  unavailable. A known contradiction with matching trust stays a contradiction.

Outcomes are conditional on agent mapping, time tolerance, declared sink independence
and observation window. They cannot certify log completeness, operator independence,
endpoint identity or actual authority. A matching key cannot cure missing evidence.
