# Method and trace schema

## Inputs and decision rule

The run uses the [draft and contract pins](sources.lock.json). The application is a finite experiment over one job, one accepted revision and two possible reviewers. It holds the criteria constant. It uses local test balances of 100 integer units. Times are offsets in seconds from 1800000000 on a local chain with ID 31337.

1. Before creation, configure the evaluator with a client (`0x1001`), provider (`0x1002`), observer (`0x1003`), original backup reviewer A (`0x1004`), alternate B (`0x1008`), criteria, initial version and the two policy switches. The client appoints this contract when creating the job and binds its ID in Open. The contract checks its address, both parties and the expiry. The client funds the job. The provider submits once at tick 1.
2. The harness checks the original `JobSubmitted` event and the exact deliverable. A trusted observer activates A for that original scope at tick 79. No assertions about the primary evaluator are derived from that simulated activation.
3. The first eligible vote must arrive by tick 90 inclusive. Settlement waits five ticks from that vote. Under `window` a contrary vote counts strictly before that boundary. Under `untilSettlement` it counts until the job settles. A qualifying conflict permanently voids that decision.
4. After such a conflict, and by 90, two distinct principals must consent to the same revised content under the original scope. Consent to a changed file opens an empty round. The record of conflict stays with the parent. The new round starts without a vote or reviewer.
5. Both principals then consent to the same reviewer for that round by 90. The creation policy permits either A or B under `allow` and only B under `replace`. Consent in an earlier phase has no effect on a later one. There is no queue of failed votes. An accepted vote in the new round starts its own five-tick wait. A second conflict exhausts this policy.
6. A valid Yes or No can settle after that wait and strictly before tick 100. The evaluator enforces this cutoff. At 100 the harness observes the balances. A separate caller attempts `claimRefund` at 101. A terminal job cannot change again.

The EVM traces use sequential calls with a controlled clock. Within a tick, the array position fixes execution order. They do not model transaction propagation or a mempool. The retry controls use direct calls and make no claim about the signing time of an off-chain message.

### Bindings

The Solidity source [Review.sol](src/Review.sol) uses Keccak-256 over ABI-encoded fields for its scopes. The initial scope includes chain, core address, evaluator contract, job ID, creation terms, version number and original content digest. A child binds the parent scope, revision number and new digest. Reviewer consents bind that child and the nominated address. The terminal reason includes a digest of the scope, reviewer, answer and first accepted time. For a fresh round the parent conflict remains available. Verifying complete history still requires ordered evidence of the calls.

These fixtures are literal UTF-8 strings with no trailing newline.

| Role | Bytes |
|---|---|
| Criteria | `tp8183-b01t-criteria-v0.4` |
| D0 original | `tp8183-b01t-deliverable-v0.4` |
| D1 revision | `tp8183-b01t-deliverable-v0.5` |
| DX mismatch control | `tp8183-b01t-deliverable-v0.6` |

The local content label D1 is separate from ThoughtProof’s trace named D1. H29 is the control for that upstream trace.

## Reading the fixtures

The fields in [cases.txt](cases.txt) are case ID, creation rule, ordered stimuli, final revised reviewer, Cutoff result, Until Settlement result and description. [generate.py](generate.py) passes only stimuli and policy switches into the EVM.

| Input | Meaning |
|---|---|
| Y0 / N0 | A votes on the original |
| Y1 / N1, YB / NB | A or B votes on the revised round |
| PP / PC | Provider or client admits D1 |
| PX | Client proposes DX |
| P0 / C0 | One principal attempts to reuse D0 |
| PA / CA, PB / CB | Provider or client names A or B |
| XA / CX | A attempts to supply a principal’s consent, or the client names A against the old scope |
| S / E / F | Settle, observe, claim refund |

The harness appends E100 and F101. Each compact [main trace](results/evm.json) and [additional trace](results/orders.json) is indexed by `case/policy`. Each step has eleven positions in this order.

```text
tick, operation, result, revisedReviewer, acceptedAt, originalConflict,
revisedConflict, coreStatus, clientBalance, providerBalance, escrowBalance
```

`-` means no child exists. `D` means a child exists with an empty reviewer seat. `A` and `B` identify the appointed reviewer. Time zero indicates no accepted vote in the current round. Conflict flags are integers. Core states 2, 3, 4 and 5 denote Submitted, Completed, Rejected and Expired. Final codes C, R and F give the first terminal transition and its tick. F results from an explicit refund call.

The harness checks the token transfer, recipient, amount, Core event and reason when applicable, supply and balances after every scheduled operation. The Python reader independently computes the state and compares each of the eleven fields. [orders.py](orders.py) also derives the appointment and outcome from positions alone. The implementations share the stimuli and operation vocabulary.

## Provenance and correction

The main 36-case fixture and three Python tests were written before the local policy implementation. The local record at 17:22:21 UTC on 27 December 2026 contains these SHA-256 digests.

- `cases.txt` — `fa46ddede58a41c5731d596418cb69587c1847d390bf2e9040b98be9af6e60f1`
- `test_model.py` — `b40a1d8346b14de2d6d99aeb44f58f2e25580eace7f387213ca2a2ad4ecbd8c3`

The record uses the local clock. There was no outside timestamp, blind evaluation or preregistration.

The permutation study was added after H17 and H18. Its first test predicted 4 paid, 8 appointed without a valid vote and 108 without appointment. It missed votes placed before the two version consents were complete. Forge and the positional calculation gave **4, 16 and 100** per policy. P097 is one example with the vote first. The correct count follows by inserting the vote at one of five positions in four eligible four-consent orders. Only the expected totals and an explanatory test comment changed. The initial test SHA-256 was `faab29cb3694fdfaf8b205a3b340a5e3746b8864512e551ea73b77220071fac3`. The main fixtures and the Solidity decision logic stayed unchanged.

## ReceiptOS Verify

[verify.mjs](verify.mjs) uses the published ReceiptOS Verify RVR adapter. This separate SHA-256 check compares fixture strings, H17 and H18 arrays, and the 72 main EVM traces with the corresponding Python predictions. Compact JSON uses sorted object keys, UTF-8, ASCII fixtures, no inter-token spaces and no final newline. Saved JSON files end with LF. File hashes therefore differ from the compact input hashes.

- The complete 72-trace input is 29,566 bytes with SHA-256 `06c7949c5f7784d7e5b56e896146572248146819da5c1ecc9f8ad51fdbeb07ae`.
- D1 against D0’s pin and H18 against H17’s expected trace both yield `REFUTED`. Recomputing those negative results gives `REPRODUCED`.
- The other five comparisons yield `VERIFIED` and `REPRODUCED`. The first and third are positive fixture controls. [The receipt summary](results/receiptos.json) contains the per-check digests.

The adapter checks byte equality. It has no rule for the legitimacy of a revision or the identity of a signer. The order sweep is checked by Python, the positional calculation and the EVM.
