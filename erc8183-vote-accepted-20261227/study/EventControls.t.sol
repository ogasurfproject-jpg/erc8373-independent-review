// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Harness, Vm} from "./Harness.t.sol";

/// Direct call returns used only for the extra controls, outside the event reader.
contract EventControls is Harness {
    function expectStep(uint8 command, string memory result, uint256 length) internal {
        vm.recordLogs();
        string memory actual = step(command);
        Vm.Log[] memory events = vm.getRecordedLogs();
        require(keccak256(bytes(actual)) == keccak256(bytes(result)), "unexpected return");
        require(events.length == length, "unexpected event count");
        if (keccak256(bytes(result)) == keccak256("ACCEPT")) {
            require(events[0].emitter == address(decision));
            require(events[0].topics[0] == keccak256("VoteAccepted(bytes32,address,bool)"));
            require(events[0].topics[1] == (command == 1 ? original : revision));
            require(events[0].topics[2] == bytes32(uint256(uint160(A))));
            require(abi.decode(events[0].data, (bool)));
        }
    }

    function setupRevision(bool cutoff) internal {
        setupJob(cutoff,true);
        vm.warp(T+85);
        expectStep(1,"ACCEPT",1);
        vm.warp(T+89);
        expectStep(2,"CONFLICT",1);
        vm.warp(T+90);
        expectStep(7,"PROPOSED",1);
        expectStep(8,"ADMIT",2);
        expectStep(12,"NOMINATE",1);
    }

    function beforeAppointment(bool cutoff, bool useOldScope) internal {
        setupRevision(cutoff);
        if (useOldScope) expectStep(1,"STALE_ROUND",0);
        else expectStep(3,"NO_MANDATE",0);
        expectStep(13,"APPOINT",2);
        require(decision.actor() == A && decision.acceptedAt() == 0);
    }

    function afterAppointment(bool cutoff) internal {
        setupRevision(cutoff);
        expectStep(13,"APPOINT",2);
        expectStep(3,"ACCEPT",1);
        expectStep(3,"REPEAT",0);
        require(decision.actor() == A && decision.acceptedAt() == T+90);
    }

    function noRevisionVote(bool cutoff) internal {
        setupRevision(cutoff);
        expectStep(18,"NO_VERDICT",0);
        expectStep(13,"APPOINT",2);
        require(decision.actor() == A && decision.acceptedAt() == 0);
    }

    function test_X3_window() public { noRevisionVote(true); }
    function test_X3_untilSettlement() public { noRevisionVote(false); }
    function test_H18_window() public { beforeAppointment(true,false); }
    function test_H18_untilSettlement() public { beforeAppointment(false,false); }
    function test_X1_window() public { beforeAppointment(true,true); }
    function test_X1_untilSettlement() public { beforeAppointment(false,true); }
    function test_X2_window() public { afterAppointment(true); }
    function test_X2_untilSettlement() public { afterAppointment(false); }
}
