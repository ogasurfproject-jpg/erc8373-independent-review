// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

// These tests use the pinned project's deployment and evidence builders.
// Each test starts from a fresh local deployment. No chain connections.
// Offset 0 tests T-1, 1 tests T, 2 tests T+1, and 3 tests T with the refund first.
import {SettlementDeadlineTest, SettlementDeadlineBaseLayoutTest} from "./SettlementDeadline.t.sol";
import {JudgeDeterministicPolicyTest} from "./JudgeDeterministicPolicy.t.sol";
import {JudgeEvaluator} from "../src/JudgeEvaluator.sol";
import {JudgeEvaluatorBaseLayout} from "../src/JudgeEvaluatorBaseLayout.sol";
import {IACP} from "../src/interfaces/IACP.sol";
import {JudgeRouter} from "../src/bnb/JudgeRouter.sol";
import {IBnbCommerce} from "../src/interfaces/IBnbCommerce.sol";

contract ReviewReference is SettlementDeadlineTest {
    function _review(bool yes, uint256 offset, bool direct) internal {
        uint256 id = _submitted();
        uint256 fundedBalance = usdc.balanceOf(client);
        vm.warp(expiredAt - 10);
        (JudgeEvaluator.Verdict memory v, bytes memory sig) = _signed(id, yes);
        vm.warp(offset == 3 ? expiredAt : expiredAt - 1 + offset);
        emit log_named_uint("deadline", expiredAt);
        emit log_named_uint("at", block.timestamp);
        if (offset == 3) {
            vm.prank(client);
            escrow.claimRefund(id);
            assertEq(usdc.balanceOf(client), fundedBalance + BUDGET);
        }
        if (offset == 3) vm.expectRevert(JudgeEvaluator.JobNotSubmitted.selector);
        else if (offset != 0) vm.expectRevert(JudgeEvaluator.SettlementClosed.selector);
        if (direct) {
            vm.prank(signer);
            judge.submitVerdict(v, sig);
        } else {
            judge.relay(v, sig);
        }
        if (offset == 0) {
            assertEq(_status(id), uint8(yes ? IACP.JobStatus.Completed : IACP.JobStatus.Rejected));
            assertEq(judge.getVerdict(id).timestamp, expiredAt - 10);
            assertEq(judge.getVerdict(id).pass, yes);
            assertEq(judge.verdictCount(), 1);
        } else {
            assertEq(judge.getVerdict(id).timestamp, 0);
            assertEq(judge.verdictCount(), 0);
            if (offset != 3) {
                assertEq(_status(id), uint8(IACP.JobStatus.Submitted));
                assertEq(usdc.balanceOf(address(escrow)), BUDGET);
                emit log_named_uint("afterRefusal", _status(id));
                vm.prank(client);
                escrow.claimRefund(id);
            }
            assertEq(_status(id), uint8(IACP.JobStatus.Expired));
        }
        assertEq(usdc.balanceOf(address(escrow)), 0);
        assertEq(usdc.balanceOf(client), fundedBalance + ((offset == 0 && yes) ? 0 : BUDGET));
        assertEq(usdc.balanceOf(provider), (offset == 0 && yes) ? BUDGET : 0);
        emit log_named_uint("final", _status(id));
        emit log_named_uint("returned", usdc.balanceOf(client) - fundedBalance);
        emit log_named_uint("paid", usdc.balanceOf(provider));
        emit log_named_uint("held", usdc.balanceOf(address(escrow)));
        emit log_named_uint("recorded", judge.verdictCount());
    }

    function test_Review_Direct_Yes_Before() external { _review(true, 0, true); }
    function test_Review_Direct_Yes_At() external { _review(true, 1, true); }
    function test_Review_Direct_Yes_RefundFirst() external { _review(true, 3, true); }
    function test_Review_Direct_Yes_After() external { _review(true, 2, true); }
    function test_Review_Direct_No_Before() external { _review(false, 0, true); }
    function test_Review_Direct_No_At() external { _review(false, 1, true); }
    function test_Review_Direct_No_RefundFirst() external { _review(false, 3, true); }
    function test_Review_Direct_No_After() external { _review(false, 2, true); }
    function test_Review_Relay_Yes_Before() external { _review(true, 0, false); }
    function test_Review_Relay_Yes_At() external { _review(true, 1, false); }
    function test_Review_Relay_Yes_RefundFirst() external { _review(true, 3, false); }
    function test_Review_Relay_Yes_After() external { _review(true, 2, false); }
    function test_Review_Relay_No_Before() external { _review(false, 0, false); }
    function test_Review_Relay_No_At() external { _review(false, 1, false); }
    function test_Review_Relay_No_RefundFirst() external { _review(false, 3, false); }
    function test_Review_Relay_No_After() external { _review(false, 2, false); }
}

contract ReviewGrace is SettlementDeadlineBaseLayoutTest {
    function _review(bool yes, uint256 offset, bool direct) internal {
        uint256 id = _submitted();
        uint256 fundedBalance = usdc.balanceOf(client);
        uint256 deadline = expiredAt + 3600;
        assertEq(escrow.EVALUATION_GRACE_PERIOD(), 3600);
        vm.warp(deadline - 10);
        (JudgeEvaluatorBaseLayout.Verdict memory v, bytes memory sig) = _signed(id, yes);
        address authorized = vm.addr(signerKey);
        vm.warp(offset == 3 ? deadline : deadline - 1 + offset);
        emit log_named_uint("deadline", deadline);
        emit log_named_uint("at", block.timestamp);
        if (offset == 3) {
            vm.prank(client);
            escrow.claimRefund(id);
            assertEq(usdc.balanceOf(client), fundedBalance + BUDGET);
        }
        if (offset == 3) vm.expectRevert(JudgeEvaluatorBaseLayout.JobNotSubmitted.selector);
        else if (offset != 0) vm.expectRevert(JudgeEvaluatorBaseLayout.SettlementClosed.selector);
        if (direct) {
            vm.prank(authorized);
            judge.submitVerdict(v, sig);
        } else {
            judge.relay(v, sig);
        }
        if (offset == 0) {
            assertEq(_status(id), uint8(yes ? IACP.JobStatus.Completed : IACP.JobStatus.Rejected));
            assertEq(judge.getVerdict(id).timestamp, deadline - 10);
            assertEq(judge.getVerdict(id).pass, yes);
            assertEq(judge.verdictCount(), 1);
        } else {
            assertEq(judge.getVerdict(id).timestamp, 0);
            assertEq(judge.verdictCount(), 0);
            if (offset != 3) {
                assertEq(_status(id), uint8(IACP.JobStatus.Submitted));
                assertEq(usdc.balanceOf(address(escrow)), BUDGET);
                emit log_named_uint("afterRefusal", _status(id));
                vm.prank(client);
                escrow.claimRefund(id);
            }
            assertEq(_status(id), uint8(IACP.JobStatus.Expired));
        }
        assertEq(usdc.balanceOf(address(escrow)), 0);
        assertEq(usdc.balanceOf(client), fundedBalance + ((offset == 0 && yes) ? 0 : BUDGET));
        assertEq(usdc.balanceOf(provider), (offset == 0 && yes) ? BUDGET : 0);
        emit log_named_uint("final", _status(id));
        emit log_named_uint("returned", usdc.balanceOf(client) - fundedBalance);
        emit log_named_uint("paid", usdc.balanceOf(provider));
        emit log_named_uint("held", usdc.balanceOf(address(escrow)));
        emit log_named_uint("recorded", judge.verdictCount());
    }

    function test_Review_Direct_Yes_Before() external { _review(true, 0, true); }
    function test_Review_Direct_Yes_At() external { _review(true, 1, true); }
    function test_Review_Direct_Yes_RefundFirst() external { _review(true, 3, true); }
    function test_Review_Direct_Yes_After() external { _review(true, 2, true); }
    function test_Review_Direct_No_Before() external { _review(false, 0, true); }
    function test_Review_Direct_No_At() external { _review(false, 1, true); }
    function test_Review_Direct_No_RefundFirst() external { _review(false, 3, true); }
    function test_Review_Direct_No_After() external { _review(false, 2, true); }
    function test_Review_Relay_Yes_Before() external { _review(true, 0, false); }
    function test_Review_Relay_Yes_At() external { _review(true, 1, false); }
    function test_Review_Relay_Yes_RefundFirst() external { _review(true, 3, false); }
    function test_Review_Relay_Yes_After() external { _review(true, 2, false); }
    function test_Review_Relay_No_Before() external { _review(false, 0, false); }
    function test_Review_Relay_No_At() external { _review(false, 1, false); }
    function test_Review_Relay_No_RefundFirst() external { _review(false, 3, false); }
    function test_Review_Relay_No_After() external { _review(false, 2, false); }
}

contract ReviewBnb is JudgeDeterministicPolicyTest {
    function _review(bool yes, uint256 offset) internal {
        uint256 id = _submittedJob();
        uint256 fundedBalance = usdc.balanceOf(client);
        uint256 deadline = commerce.getJob(id).expiredAt;
        vm.warp(deadline - 10);
        bytes memory evidence = _evidence(_verdict(id, yes), signerKey);
        vm.warp(offset == 3 ? deadline : deadline - 1 + offset);
        emit log_named_uint("deadline", deadline);
        emit log_named_uint("at", block.timestamp);
        if (offset == 3) {
            vm.prank(client);
            commerce.claimRefund(id);
            assertEq(usdc.balanceOf(client), fundedBalance + BUDGET);
        }
        if (offset == 0) {
            vm.prank(relayer);
            router.settle(id, evidence);
            assertEq(uint8(commerce.getJob(id).status),
                uint8(yes ? IBnbCommerce.JobStatus.Completed : IBnbCommerce.JobStatus.Rejected));
        } else {
            (uint8 verdict, bytes32 reason) = policy.check(id, evidence);
            assertEq(verdict, 0);
            assertEq(reason, bytes32(0));
            vm.expectRevert(JudgeRouter.NotDecided.selector);
            router.settle(id, evidence);
            if (offset != 3) {
                assertEq(uint8(commerce.getJob(id).status), uint8(IBnbCommerce.JobStatus.Submitted));
                assertEq(usdc.balanceOf(address(commerce)), BUDGET);
                emit log_named_uint("afterRefusal", uint8(commerce.getJob(id).status));
                vm.prank(client);
                commerce.claimRefund(id);
            }
            assertEq(uint8(commerce.getJob(id).status), uint8(IBnbCommerce.JobStatus.Expired));
        }
        assertEq(usdc.balanceOf(address(commerce)), 0);
        assertEq(usdc.balanceOf(client), fundedBalance + ((offset == 0 && yes) ? 0 : BUDGET));
        assertEq(usdc.balanceOf(provider), (offset == 0 && yes) ? BUDGET : 0);
        emit log_named_uint("final", uint8(commerce.getJob(id).status));
        emit log_named_uint("returned", usdc.balanceOf(client) - fundedBalance);
        emit log_named_uint("paid", usdc.balanceOf(provider));
        emit log_named_uint("held", usdc.balanceOf(address(commerce)));
    }

    function test_Review_Router_Yes_Before() external { _review(true, 0); }
    function test_Review_Router_Yes_At() external { _review(true, 1); }
    function test_Review_Router_Yes_RefundFirst() external { _review(true, 3); }
    function test_Review_Router_Yes_After() external { _review(true, 2); }
    function test_Review_Router_No_Before() external { _review(false, 0); }
    function test_Review_Router_No_At() external { _review(false, 1); }
    function test_Review_Router_No_RefundFirst() external { _review(false, 3); }
    function test_Review_Router_No_After() external { _review(false, 2); }
}
