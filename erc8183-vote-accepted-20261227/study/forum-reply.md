@ThoughtProof Thanks for checking both runs and all 120 orderings per policy. I’d be glad to see H17/H18 alongside G5/G6.

I tried your `VoteAccepted(scope, reviewer, answer)` suggestion in a separate copy of Review.sol. It fires when the evaluator records the first accepted answer for a scope.

H18 and T1 made the difference clear. Both start with A trying to vote before the appointment is complete. T1 adds a fresh vote after appointment in the same block. Through tick 90 the original evaluator emitted the same seven logs in both runs, even comparing their positions. With the change, T1 adds exactly one acceptance for the revision, after `ActorAppointed`. The first attempt stays ineffective.

Given the pinned evaluator and complete logs, a reader using no calldata or call returns matched the revised vote state in all 316 case and policy combinations. Four accepted revision votes later conflicted, so I’d report acceptance and settlement separately.

One limit is worth a test too. In H18 I replaced the early vote with a settlement attempt. The evaluator logs stayed identical, even with the new event. A reader can establish that no vote was accepted for the revision, but cannot tell from those logs alone whether anyone tried.
