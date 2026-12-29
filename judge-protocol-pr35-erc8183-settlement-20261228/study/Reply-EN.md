Thanks, Vijaygopal. I checked `c5640848` locally with 40 additional cases using your fixtures. They covered both verdicts, direct submission and relay on the reference and one-hour grace layouts, and the BNB router with a mock kernel. At the deadline, all ten pairs agreed on balances and terminal state in both call orders. A timely No and a later refund returned the same amount to the client on all five routes. The terminal record distinguished `Rejected` from `Expired`.

One UI detail I’d fix before merging. With the simulated clocks aligned, the verifier offered “Ask the judge to rule now” at every whole second from 60 down to 1 remaining. The service declined all 60 new requests with `result=expired` and `status=Submitted`. No signing or transaction submission occurred in those cases. In a separate jsdom test with the local API handler, the button became active again after each refusal at 60, 31, 30 and 1 seconds.

Could the hosted page use `GET /api/judge?jobId=…` to check eligibility and keep the button disabled after that refusal? I’d show “Too late to start a ruling” separately from “Refund available.” The 30-second margin applies to work already in progress.

This was a local check of the proposed code. I didn’t rerun the eight-target fork comparison or test a deployed site.
