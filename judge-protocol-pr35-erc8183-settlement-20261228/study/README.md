# Judge Protocol PR #35 · Settlement at the refund deadline

Independent local review · 28 December 2026, Pittsburgh · [PR #35](https://github.com/vijaygopalbalasa/judge-protocol/pull/35) · [Pinned source](https://github.com/vijaygopalbalasa/judge-protocol/tree/c5640848bc48b12106c07ac2f2cca6b0f98f461c)

**The new evaluator code respected the deadline in 40 of 40 local tests. The verifier page still offers a ruling during the last minute, when the service already declines every new request.** I would address that mismatch before merging. I found no incorrect transfer in these scenarios.

## One actionable finding

**User interface · Arc testnet configuration · New ruling requests**

I set the browser, service and simulated chain to the same time and supplied a submitted job with no existing verdict. I tested every whole second from 65 seconds before the deadline through 5 seconds after it. The page offered the action in all 60 cases with 1–60 seconds remaining. The service returned `expired` for each. The test recorded zero signing calls and zero transaction submissions in those 60 cases.

| Seconds remaining | Page on a fresh read | Service for a new ruling | In-flight ruling at its last check |
|---|---|---|---|
| 61 | Button visible | Proceeds | Proceeds |
| 60, 31 | Button visible | Declines | Proceeds |
| 30, 1 | Button visible | Declines | Stops |
| 0, −1 | Shows refund guidance | Declines | Stops |

In a separate DOM test, I clicked the button with 60, 31, 30 and 1 seconds left. The in-process POST handler returned `expired` four times. The page showed the reason, then enabled the button again every time. A separate GET probe at each point returned `result=expired` with `status=Submitted`. The page itself did not issue that probe. The test used jsdom and in-memory responses. Neither a deployed website nor a wallet was involved.

The [page](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/web/app.js#L673-L682) uses the browser clock and `expiredAt`. The [click handler](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/web/main.js#L210-L229) re-enables the action after a refusal. The [service](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/judge-service/src/engine.js#L268-L294) uses the later of its own clock and the latest block. It requires more than 60 seconds to start and more than 30 seconds at the settlement check for work already in progress. These are sampled conditions. They give no guarantee about transaction arrival.

**Suggested change.** Have the hosted route consult the existing [GET status endpoint](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/judge-service/api/judge.js#L17-L26) for request eligibility. Recheck on stale views and keep a refused request disabled. Show a distinct message while new requests are closed and the refund is still pending. Base refund availability on chain time and the applicable escrow rules. Report a completed refund only when the terminal record supports it. Preserve the distinction between a closed request window and a transient service error.

The clock-offset controls illustrate why a browser countdown alone is insufficient. With the chain at the deadline and the wall clock five seconds behind, the page still offered a new request. With one second remaining on the chain and the wall clock five seconds ahead, the page took the deadline branch early.

[71 aligned samples, six clock offsets and eight settlement checks](evidence/service-ui.json) · [Rendered button and handler responses](evidence/button.json)

## Why the terminal record matters

I used a test verdict signed ten seconds before the applicable deadline `T`. Five routes cover direct submission and relay on the reference evaluator, direct submission and relay with the one-hour grace period, and the BNB router over a mock kernel. Each route runs Yes and No against four schedules. All jobs start from a fresh local deployment.

| Schedule | Yes | No | What the observer can establish |
|---|---|---|---|
| Verdict at T−1 | Completed | Rejected | The evaluator settled in time |
| Verdict at T, then refund | Expired | Expired | The refusal left the job Submitted until the refund |
| Verdict at T+1, then refund | Expired | Expired | A late refusal alone left the escrow funded |
| Refund at T, then verdict at T | Expired | Expired | The refund already ended the job |

All **10 pairs at T** agreed on terminal status and balances across the two orders. These were sequential calls at a fixed timestamp in Foundry. The check covers no live block production, ordering service or network inclusion.

For **all five routes**, a timely No and an expired job with a refund returned the same 5,000,000 mock token units to the client. The provider got zero in both. The terminal record distinguished `Rejected` from `Expired`. As a negative control, the offline checker rejects an expiry relabelled as a rejection while all balances stay fixed.

The [reference evaluator](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/contracts/src/JudgeEvaluator.sol#L235-L242) and [BNB policy](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/contracts/src/bnb/JudgeDeterministicPolicy.sol#L195-L197) use `expiredAt` here. The [Base-layout evaluator](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/contracts/src/JudgeEvaluatorBaseLayout.sol#L410-L425) includes the escrow's grace period. The upstream [E4/G4 fixtures](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/contracts/test/SettlementDeadline.t.sol#L16-L17) credit the forum discussion. The [draft state machine](https://eips.ethereum.org/EIPS/eip-8183#state-machine) describes the refund transition. The shared settlement cutoff is a [separate proposal](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/docs/CONFORMANCE.md#L76-L93).

[Measured records](evidence/boundary.csv) · [Forge output](evidence/boundary.log) · [Independent assertions using the project's fixtures](checks/ReviewBoundary.t.sol)

## Coverage and limits

| Local run | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Project Forge tests on Windows | 417 | 0 | 305 |
| Project Node tests on Ubuntu | 637 | 0 | 0 |
| Additional deadline tests | 40 | 0 | 0 |

- Forge built with warnings. The 417 include all 11 settlement deadline tests and the 36-case proposed-rule self-check on a synthetic escrow. The 305 skips comprise 35 fork cases, 252 cases across seven disabled target suites and 18 optional cases across three suites. They have no independent result here.
- Node on Ubuntu passed 349 service, 148 web, 45 kit, 20 MCP and 75 agent tests. On native Windows, 635 passed and two failed on Unix assumptions in [the service test](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/judge-service/test/bnb.test.js#L169) and [the web test](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/web/test/copy.test.mjs#L77). Both lines predate this PR. The separate clock and DOM outputs matched byte for byte on Windows and Ubuntu.
- The unchanged RVR/ERC-8404 profile passed its own gate and focused Python test. Its report counted 31 semantic cases, 74 gate cases and five byte vectors. This check covers that existing profile. It gives no extra evidence about the new cutoff.
- [GitHub Actions](https://github.com/vijaygopalbalasa/judge-protocol/actions/runs/52414121446) reported eight successful jobs. The preview-comment check also passed. GitHub separately reported a failed Vercel deployment status on the head and base. The cause remains unverified.
- The author's [eight-target table](https://github.com/vijaygopalbalasa/judge-protocol/blob/c5640848bc48b12106c07ac2f2cca6b0f98f461c/docs/conformance-matrix.md#L37-L49) reports seven order-dependent results. I checked the counts in the table. I did not repeat the fork experiments. The G2 column also records a refused refund at the boundary, so equal outcomes there cannot establish the proposed rule. No conclusion about current deployments follows from these local tests.

[Reproduce the checks](REPRODUCE.md) · [Exact revision and CI snapshot](evidence/revision.json) · [Test counts by suite](evidence/test-runs.json) · [Author's table transcribed separately](evidence/published-matrix.json)
