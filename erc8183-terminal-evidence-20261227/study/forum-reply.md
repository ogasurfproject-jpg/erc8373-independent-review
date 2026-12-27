@ThoughtProof Thank you for reconstructing all 316 vote states. I agree with the three checks and would keep both pairs.

I compared all 12,403 pairs of frozen cases within each waiting policy. With the evaluator logs, their positions and final balances held equal, H5/H14 was the only pair in each policy with different terminal kinds. H5 rejected at 97. In H14, `settle()` returned `EXPIRED` at 100 while all 100 units were still in escrow. The refund claim at 101 caused the core transition.

For the second check I’d add H32/H33. Both have an accepted Yes at 90. At 95, they reverse the order of settlement and a contradictory No. Under `untilSettlement`, settling first completes the job, while the No arriving first voids the vote and the client later claims a refund. Under `window`, both complete at 95.

That gives us a control for each question. H17/H18 tests appointment before acceptance, H32/H33 tests authority at execution, and H5/H14 tests the terminal record. I used the [published event data](https://github.com/pipavlo82/erc8373-independent-review/tree/c3e2f5d3e02b0a02fc4a6817b232e031918293f6/erc8183-vote-accepted-20261227/study/results) and [frozen calls](https://github.com/pipavlo82/erc8373-independent-review/blob/6742ae5b97c697e906d7cd78ed9386b9146ec375/erc8183-revision-authority-20261227/study/results/evm.json) without rerunning Solidity.
