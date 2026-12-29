# ERC-8183 · What can still happen in the last minute?

Pavlo Tvardovskyi (@pipavlo82) with AI assistance · [Judge Protocol PR #35](https://github.com/vijaygopalbalasa/judge-protocol/pull/35) · [Source at c5640848](https://github.com/vijaygopalbalasa/judge-protocol/tree/c5640848bc48b12106c07ac2f2cca6b0f98f461c)

**With 60 seconds left, the verifier offered a new ruling. The service declined it. The job was still submitted and the refund window had yet to open.** I saw the same result at every whole second from 60 through 1 remaining in the local Arc testnet configuration.

[Report](study/README.md) · [Replay instructions](study/REPRODUCE.md) · [Download ZIP](Judge-Protocol-PR35-20261228-EN.zip?raw=true) · [ZIP checksum](Judge-Protocol-PR35-20261228-EN.zip.sha256)

## Three decisions at the boundary

| Time left | Will the service start a ruling? | Does an in-progress ruling clear the time check? | Is a client refund available in the reference fixture? |
|---|---|---|---|
| 61 seconds | Yes | Yes | No |
| 60 or 31 seconds | No | Yes | No |
| 30 or 1 second | No | No | No |
| At the deadline | No | No | Yes, if still eligible and unclaimed |

With 60, 31, 30 and 1 seconds left I clicked the button in a local DOM test. All four refusals re-enabled the button. I would use the hosted service's status to decide whether to offer a new ruling, and escrow state and chain time to decide what to say about refunds.

[Button responses](study/evidence/button.json) · [Clock sweep](study/evidence/service-ui.json) · [Regression check](study/REPRODUCE.md#optional-failing-regression-check)

## What the client balance leaves out

All 40 additional contract cases passed. The two call orders at the deadline agreed on terminal status and balances in all ten pairs. Across five routes, a No one second before the cutoff and a No attempted at the cutoff followed by a refund left the same amounts with both parties. The first job ended `Rejected`. The second remained `Submitted` until the client claimed the refund, then became `Expired`.

[40 measured records](study/evidence/boundary.csv) · [Test code](study/checks/ReviewBoundary.t.sol) · [Forge log](study/evidence/boundary.log) · [Related H5/H14 comparison](../erc8183-terminal-evidence-20261227/README.md)

These are local checks of the proposed code using upstream fixture builders. The upstream eight-target comparison remains separately attributed. No deployed site, live chain or real payment was tested.

Run `python3 -B checks/verify.py` from `study/` or the extracted bundle to check the saved observations. The optional UI regression command exits 1 on the reviewed revision because it detects the mismatch.

Original review materials follow the repository's [CC0 dedication](../LICENSE.md). The Solidity test carries its MIT notice. The upstream [Judge Protocol code and fixtures](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/LICENSE) remain under their own license.
