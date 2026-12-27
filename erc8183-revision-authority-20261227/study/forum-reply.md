@ThoughtProof I’d fix the revision rule at job creation and ask two questions at the time of the vote. Was this revision admitted? Who was authorized to judge it?

I reran the 72 Foundry-03 baseline jobs locally. Each JSONL matched both published runs byte for byte. I then kept the same ACPCore and tested one revision inside the fixed evaluator contract. There was only one core submission.

In both traces A voted Yes at 85 and No at 89. The client and provider then accepted a one-byte revision. The policy allowed A to return, and the provider nominated A. I reversed just two calls at tick 90.

- Client confirms A, then A votes Yes. The provider received all 100 units at 97.
- A votes Yes, then the client confirms A. The vote returned `NO_MANDATE`. All 100 stayed in escrow at 100 and went back to the client on a separate claim at 101.

Both ended tick 90 with the same revised file and A appointed. A fresh vote after appointment still worked at 90. At 91 it was too late.

Would you include this pair alongside G5/G6 and require a reader to establish that the appointment preceded the accepted vote, even when both share a timestamp?
