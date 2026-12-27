// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ACPCore} from "acp/ACPCore.sol";
import {IACP} from "acp/interfaces/IACP.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {Review} from "../src/Review.sol";

contract TestUnits is ERC20 {
    constructor(address client) ERC20("Lab units", "LAB") { _mint(client, 100); }
}

interface Vm {
    struct Log {bytes32[] topics; bytes data; address emitter;}
    function warp(uint256) external;
    function prank(address) external;
    function recordLogs() external;
    function getRecordedLogs() external returns (Log[] memory);
    function writeLine(string calldata, string calldata) external;
    function toString(uint256) external pure returns (string memory);
}

abstract contract Harness {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    address constant CLIENT = address(0x1001);
    address constant PROVIDER = address(0x1002);
    address constant OBSERVER = address(0x1003);
    address constant A = address(0x1004);
    address constant B = address(0x1008);
    uint256 constant T = 1800000000;
    bytes32 constant K = keccak256("tp8183-b01t-criteria-v0.4");
    bytes32 constant D0 = keccak256("tp8183-b01t-deliverable-v0.4");
    bytes32 constant D1 = keccak256("tp8183-b01t-deliverable-v0.5");
    bytes32 constant DX = keccak256("tp8183-b01t-deliverable-v0.6");

    ACPCore core;
    TestUnits token;
    Review decision;
    uint256 job;
    bytes32 original;
    bytes32 revision;

    function setupJob(bool cutoff, bool permitReturn) internal {
        vm.warp(T);
        token = new TestUnits(CLIENT);
        core = new ACPCore(address(token));
        decision = new Review(IACP(address(core)),CLIENT,PROVIDER,OBSERVER,A,B,K,D0,cutoff,permitReturn);
        vm.prank(CLIENT);
        job = core.createJob(PROVIDER,address(decision),T+100,"Fixed evaluator and criteria",address(0));
        vm.prank(CLIENT);
        decision.bind(job);
        original = decision.scope();
        revision = decision.candidate(D1);
        vm.prank(CLIENT);
        core.setBudget(job,100,"");
        vm.prank(CLIENT);
        token.approve(address(core),100);
        vm.prank(CLIENT);
        core.fund(job,100,"");
        vm.warp(T+1);
        vm.recordLogs();
        vm.prank(PROVIDER);
        core.submit(job,bytes("tp8183-b01t-deliverable-v0.4"),"");
        Vm.Log[] memory logs = vm.getRecordedLogs();
        require(logs.length==1 && logs[0].emitter==address(core));
        require(logs[0].topics[0]==keccak256("JobSubmitted(uint256,bytes)") && logs[0].topics[1]==bytes32(job));
        require(keccak256(abi.decode(logs[0].data,(bytes)))==D0);
        require(token.balanceOf(address(core))==100 && core.getJob(job).evaluator==address(decision));
        vm.warp(T+79);
        vm.prank(OBSERVER);
        decision.activate(original);
    }

    function step(uint8 cmd) internal returns (string memory) {
        if (cmd==1 || cmd==2) {
            vm.prank(A); return decision.vote(original,cmd==1);
        }
        if (cmd>=3 && cmd<=6) {
            vm.prank(cmd>=5?B:A); return decision.vote(revision,cmd==3 || cmd==5);
        }
        if (cmd>=7 && cmd<=11) {
            vm.prank(cmd==7 || cmd==10 ? PROVIDER : CLIENT);
            return decision.approveVersion(original,cmd>=10?D0:(cmd==9?DX:D1));
        }
        if (cmd>=12 && cmd<=17) {
            vm.prank(cmd==16?A:((cmd==12 || cmd==14)?PROVIDER:CLIENT));
            return decision.approveActor(cmd==17?original:revision,cmd==14 || cmd==15 ? B:A);
        }
        if (cmd==18) return decision.settle();
        if (cmd==19) return "OBSERVE";
        require(cmd==20);
        try core.claimRefund(job) { return "REFUND"; }
        catch {
            if (uint256(core.getJob(job).status)>2) return "TERMINAL";
            require(block.timestamp<T+100);
            return "EARLY";
        }
    }

    function verifyEffects(Vm.Log[] memory logs,uint256 beforeState,uint256 afterState) internal view {
        uint256 transfers;
        uint256 transitions;
        for(uint256 i=0;i<logs.length;i++){
            Vm.Log memory l = logs[i];
            if (l.emitter==address(token)){
                require(l.topics[0]==keccak256("Transfer(address,address,uint256)"));
                require(l.topics[1]==bytes32(uint256(uint160(address(core)))));
                require(l.topics[2]==bytes32(uint256(uint160(afterState==3 ? PROVIDER : CLIENT))));
                require(abi.decode(l.data,(uint256))==100);
                transfers++;
            }
            if(l.emitter==address(core)){
                require(l.topics[1]==bytes32(job));
                if(afterState==5) require(l.topics[0]==keccak256("JobExpired(uint256)"));
                else {
                    require(l.topics[0]==(afterState==3 ? keccak256("JobCompleted(uint256,bytes)") : keccak256("JobRejected(uint256,bytes)")));
                    bytes memory why = abi.decode(l.data,(bytes));
                    bytes32 digest = keccak256(abi.encode(decision.scope(),decision.actor(),afterState==3,decision.acceptedAt()));
                    require(keccak256(why)==keccak256(abi.encode(digest)));
                }
                transitions++;
            }
        }
        require(transfers==transitions && transfers==(beforeState==afterState?0:1));
        if(beforeState>2) require(beforeState==afterState);
        require(token.totalSupply()==100 && token.balanceOf(address(core))==(afterState==2?100:0));
        require(token.balanceOf(CLIENT)==(afterState==4 || afterState==5?100:0));
        require(token.balanceOf(PROVIDER)==(afterState==3?100:0));
    }
    function record(string memory path,uint8 tick,uint8 cmd,string memory outcome,uint256 st) internal {
        string memory who = decision.scope()==original?"-":(decision.actor()==A?"A":(decision.actor()==B?"B":"D"));
        uint256 at = decision.acceptedAt();
        string memory left = string.concat(vm.toString(tick),",",vm.toString(cmd),",",outcome,",",who,",",vm.toString(at==0?0:at-T));
        string memory state = string.concat(decision.oldConflict()?",1":",0",decision.revisedConflict()?",1":",0",",",vm.toString(st));
        string memory money = string.concat(",",vm.toString(token.balanceOf(CLIENT)),",",vm.toString(token.balanceOf(PROVIDER)),",",vm.toString(token.balanceOf(address(core))));
        vm.writeLine(path,string.concat(left,state,money));
    }
    function simulate(string memory name, bool cutoff, bool permitReturn, bytes memory events) internal {
        setupJob(cutoff,permitReturn);
        string memory path = string.concat("raw/",name,".csv");
        for(uint256 i=0; i<events.length; i+=2){
            uint8 t=uint8(events[i]);
            uint8 cmd=uint8(events[i+1]);
            vm.warp(T+t);
            uint256 beforeState = uint256(core.getJob(job).status);
            vm.recordLogs();
            string memory outcome = step(cmd);
            Vm.Log[] memory logs = vm.getRecordedLogs();
            uint256 st = uint256(core.getJob(job).status);
            verifyEffects(logs,beforeState,st);
            record(path,t,cmd,outcome,st);
        }
        require(uint256(core.getJob(job).status)>2);
    }
}

contract Boundaries is Harness {
    function test_versionIsNotASecondCoreSubmission() external {
        setupJob(true,true);
        vm.prank(PROVIDER);
        try core.submit(job,bytes("tp8183-b01t-deliverable-v0.5"),"") {
            revert("An unexpected second submit");
        } catch Error(string memory why) {
            require(keccak256(bytes(why))==keccak256("ACPCore: job not Funded"));
        }
        require(uint256(core.getJob(job).status)==2);
    }
    function testFuzz_versionNeedsBothPrincipals(bytes32 another) external {
        setupJob(true,true);
        vm.warp(T+85); step(1);
        vm.warp(T+89); step(2); step(7);
        if (another==D1) another=DX;
        vm.prank(CLIENT); decision.approveVersion(original,another);
        require(decision.oldConflict() && decision.scope()==original);
    }
    function testFuzz_wrongScopeDoesNotAppoint(bytes32 another) external {
        setupJob(false,true);
        vm.warp(T+85); step(2);
        vm.warp(T+89); step(1); step(7); step(8); step(12);
        if (another==revision) another=original;
        vm.prank(CLIENT); decision.approveActor(another,A);
        require(decision.actor()==address(0) && decision.oldConflict());
    }
}
