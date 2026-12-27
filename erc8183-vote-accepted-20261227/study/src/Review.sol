// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import {IACP} from "acp/interfaces/IACP.sol";

/// Finite experiment for one job, one revision and two pre-agreed reviewers.
/// The evaluator contract remains fixed for the job. Calls model identified actors.
/// The experiment checks the initial JobSubmitted log in the harness.
contract Review {
    IACP public immutable core;
    address public immutable client;
    address public immutable provider;
    address public immutable observer;
    address public immutable originalActor;
    address public immutable substitute;
    bytes32 public immutable terms;
    bytes32 public immutable originalContent;
    uint256 public immutable origin;
    bool public immutable cutoff;
    bool public immutable permitReturn;
    uint256 public jobId;
    bytes32 public scope;
    bytes32 public initialScope;
    bool public active;
    address public actor;
    bool public oldConflict;
    bool public revisedConflict;
    uint256 public acceptedAt;
    bool public yes;
    mapping(bytes32=>uint8) private agreements;

    event Consent(bytes32 indexed subject,address indexed principal,uint8 participants);
    event VersionOpened(bytes32 indexed parent,bytes32 indexed child,bytes32 content);
    event ActorAppointed(bytes32 indexed round,address indexed reviewer);
    event Conflict(bytes32 indexed round,address indexed reviewer);
    event VoteAccepted(bytes32 indexed scope,address indexed reviewer,bool answer);

    constructor(IACP c,address buyer,address seller,address reporter,address a,address b,
        bytes32 criteria,bytes32 v0,bool useCutoff,bool mayReturn) {
        require(a!=b && buyer!=seller && a!=buyer && a!=seller && b!=buyer && b!=seller);
        require(buyer!=address(0) && seller!=address(0) && a!=address(0) && b!=address(0));
        core=c; client=buyer; provider=seller; observer=reporter;
        originalActor=a; substitute=b; origin=block.timestamp;
        cutoff=useCutoff; permitReturn=mayReturn; originalContent=v0;
        terms=keccak256(abi.encode("revision-policy/1",criteria,useCutoff,mayReturn,buyer,seller,reporter,a,b,block.timestamp));
    }
    function bind(uint256 id) external {
        require(msg.sender==client && id!=0 && jobId==0);
        IACP.Job memory j=core.getJob(id);
        require(j.client==client && j.provider==provider && j.evaluator==address(this));
        require(j.status==IACP.JobStatus.Open && j.expiredAt==origin+100);
        jobId=id;
        scope=keccak256(abi.encode(block.chainid,address(core),address(this),id,terms,uint256(0),originalContent));
        initialScope=scope;
        actor=originalActor;
    }
    function activate(bytes32 subject) external {
        require(msg.sender==observer && !active && jobId!=0 && subject==initialScope);
        require(core.getJob(jobId).status==IACP.JobStatus.Submitted && block.timestamp<origin+80);
        active=true;
    }
    function candidate(bytes32 digest) public view returns(bytes32) {
        return keccak256(abi.encode("version",initialScope,uint256(1),digest));
    }
    function isOpen() private view returns(bool){
        return active && core.getJob(jobId).status==IACP.JobStatus.Submitted;
    }
    function principal() private view returns(uint8){
        return msg.sender==client?1:(msg.sender==provider?2:0);
    }
    function consent(bytes32 subject) private returns(bool) {
        agreements[subject] |= principal();
        emit Consent(subject,msg.sender,agreements[subject]);
        return agreements[subject]==3;
    }
    function approveVersion(bytes32 parent,bytes32 digest) external returns(string memory) {
        if(!isOpen()) return "TERMINAL";
        if(scope!=initialScope) return "USED";
        if(!oldConflict) return "NO_CONFLICT";
        if(block.timestamp>origin+90) return "TOO_LATE";
        if(principal()==0) return "NOT_PRINCIPAL";
        if(parent!=scope) return "STALE_ROUND";
        if(digest==originalContent || digest==bytes32(0)) return "UNCHANGED";
        bytes32 child=candidate(digest);
        if(!consent(child)) return "PROPOSED";
        scope=child;
        actor=address(0);
        acceptedAt=0;
        yes=false;
        emit VersionOpened(initialScope,child,digest);
        return "ADMIT";
    }
    function approveActor(bytes32 round,address nominee) external returns(string memory) {
        if(!isOpen()) return "TERMINAL";
        if(scope==initialScope) return "NO_ROUND";
        if(block.timestamp>origin+90) return "TOO_LATE";
        if(principal()==0) return "NOT_PRINCIPAL";
        if(round!=scope) return "STALE_ROUND";
        if(nominee!=substitute && (nominee!=originalActor || !permitReturn)) return "BARRED";
        if(actor!=address(0)) return "USED";
        if(!consent(keccak256(abi.encode("appointment",scope,nominee)))) return "NOMINATE";
        actor=nominee;
        emit ActorAppointed(scope,nominee);
        return "APPOINT";
    }
    function voided() private view returns(bool) {
        return scope==initialScope ? oldConflict : revisedConflict;
    }
    function vote(bytes32 round,bool answer) external returns(string memory) {
        if(!isOpen()) return "TERMINAL";
        if(scope!=round) return scope==initialScope?"NO_ROUND":"STALE_ROUND";
        if(actor==address(0)) return "NO_MANDATE";
        if(msg.sender!=actor) return "OTHER_ACTOR";
        if(voided()) return "VOID";
        if(acceptedAt==0){
            if(block.timestamp>origin+90) return "TOO_LATE";
            acceptedAt=block.timestamp; yes=answer;
            emit VoteAccepted(scope,msg.sender,answer);
            return "ACCEPT";
        }
        if(yes==answer) return "REPEAT";
        if(cutoff && block.timestamp>=acceptedAt+5) return "LATE_EVIDENCE";
        if(scope==initialScope) oldConflict=true;
        else revisedConflict=true;
        emit Conflict(scope,actor);
        return "CONFLICT";
    }
    function settle() external returns(string memory) {
        if(!isOpen()) return "TERMINAL";
        if(voided()) return "VOID";
        if(acceptedAt==0) return "NO_VERDICT";
        if(block.timestamp<acceptedAt+5) return "WAIT";
        if(block.timestamp>=origin+100) return "EXPIRED";
        bytes memory reason=abi.encode(keccak256(abi.encode(scope,actor,yes,acceptedAt)));
        if(yes) core.complete(jobId,reason,"");
        else core.reject(jobId,reason,"");
        return yes?"COMPLETE":"REJECT";
    }
}
