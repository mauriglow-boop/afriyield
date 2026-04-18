// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/Governance.sol";
import "../src/AfriYieldToken.sol";

/**
 * @title GovernanceTest
 * @dev Comprehensive test suite for Governance contract
 */
contract GovernanceTest is Test {
    Governance public governance;
    AfriYieldToken public token;

    address public owner;
    address public proposer;
    address public voter1;
    address public voter2;
    address public voter3;
    address public executor;

    uint256 constant VOTING_DELAY = 1 days;
    uint256 constant VOTING_PERIOD = 7 days;
    uint256 constant PROPOSAL_THRESHOLD = 1000 * 10**18; // 1000 AYC
    uint256 constant QUORUM_PERCENTAGE = 10; // 10%

    bytes32 constant PROPOSAL_TYPE = keccak256("GENERAL");

    function setUp() public {
        owner = address(this);
        proposer = address(0x1111);
        voter1 = address(0x2222);
        voter2 = address(0x3333);
        voter3 = address(0x4444);
        executor = address(0x5555);

        // Deploy token
        token = new AfriYieldToken();
        token.mint(owner, 1_000_000 * 10**18); // 1M tokens

        // Deploy governance
        governance = new Governance(address(token));

        // Setup initial token distribution
        token.transfer(proposer, PROPOSAL_THRESHOLD * 2);
        token.transfer(voter1, 10_000 * 10**18);   // 10K tokens
        token.transfer(voter2, 25_000 * 10**18);   // 25K tokens
        token.transfer(voter3, 5_000 * 10**18);    // 5K tokens

        // Set executor
        governance.setExecutor(executor);
    }

    function testInitialSetup() public {
        assertEq(address(governance.token()), address(token));
        assertEq(governance.votingDelay(), VOTING_DELAY);
        assertEq(governance.votingPeriod(), VOTING_PERIOD);
        assertEq(governance.proposalThreshold(), PROPOSAL_THRESHOLD);
        assertEq(governance.quorumPercentage(), QUORUM_PERCENTAGE);
        assertEq(governance.executor(), executor);
    }

    function testPropose() public {
        string memory description = "Test proposal to increase rewards";
        address[] memory targets = new address[](1);
        uint256[] memory values = new uint256[](1);
        bytes[] memory calldatas = new bytes[](1);

        targets[0] = address(governance);
        values[0] = 0;
        calldatas[0] = abi.encodeWithSignature("setVotingPeriod(uint256)", 10 days);

        vm.prank(proposer);
        uint256 proposalId = governance.propose(targets, values, calldatas, description);

        (
            uint256 id,
            address proposer_addr,
            uint256 startBlock,
            uint256 endBlock,
            string memory desc,
            bool executed,
            bool canceled
        ) = governance.proposals(proposalId);

        assertEq(id, proposalId);
        assertEq(proposer_addr, proposer);
        assertEq(desc, description);
        assertFalse(executed);
        assertFalse(canceled);
        assertGt(startBlock, 0);
        assertEq(endBlock, startBlock + VOTING_PERIOD);
    }

    function testProposeInsufficientTokens() public {
        // Create user with insufficient tokens
        address poorUser = address(0x6666);
        token.transfer(poorUser, PROPOSAL_THRESHOLD / 2);

        string memory description = "Proposal with insufficient tokens";
        address[] memory targets = new address[](0);
        uint256[] memory values = new uint256[](0);
        bytes[] memory calldatas = new bytes[](0);

        vm.prank(poorUser);
        vm.expectRevert();
        governance.propose(targets, values, calldatas, description);
    }

    function testCastVote() public {
        // Create proposal first
        uint256 proposalId = _createTestProposal();

        // Fast forward past voting delay
        vm.warp(block.timestamp + VOTING_DELAY + 1);

        // Cast vote
        vm.prank(voter1);
        governance.castVote(proposalId, 1); // For

        (uint256 againstVotes, uint256 forVotes, uint256 abstainVotes) = governance.proposalVotes(proposalId);
        assertEq(forVotes, token.balanceOf(voter1));
    }

    function testCastVoteTwice() public {
        uint256 proposalId = _createTestProposal();
        vm.warp(block.timestamp + VOTING_DELAY + 1);

        vm.prank(voter1);
        governance.castVote(proposalId, 1); // For

        vm.prank(voter1);
        vm.expectRevert();
        governance.castVote(proposalId, 0); // Try to vote again
    }

    function testCastVoteBeforeStart() public {
        uint256 proposalId = _createTestProposal();

        vm.prank(voter1);
        vm.expectRevert();
        governance.castVote(proposalId, 1);
    }

    function testCastVoteAfterEnd() public {
        uint256 proposalId = _createTestProposal();
        vm.warp(block.timestamp + VOTING_DELAY + VOTING_PERIOD + 1);

        vm.prank(voter1);
        vm.expectRevert();
        governance.castVote(proposalId, 1);
    }

    function testExecuteProposal() public {
        uint256 proposalId = _createTestProposal();
        vm.warp(block.timestamp + VOTING_DELAY + 1);

        // Cast votes - need quorum
        uint256 totalSupply = token.totalSupply();
        uint256 quorumVotes = (totalSupply * QUORUM_PERCENTAGE) / 100;

        // Have voter2 cast enough votes to reach quorum
        vm.prank(voter2);
        governance.castVote(proposalId, 1); // For

        // Fast forward to end of voting
        vm.warp(block.timestamp + VOTING_PERIOD + 1);

        // Execute
        vm.prank(executor);
        governance.execute(proposalId);

        (, , , , , bool executed, ) = governance.proposals(proposalId);
        assertTrue(executed);

        // Check that the action was executed (voting period should be changed)
        assertEq(governance.votingPeriod(), 10 days);
    }

    function testExecuteProposalWithoutQuorum() public {
        uint256 proposalId = _createTestProposal();
        vm.warp(block.timestamp + VOTING_DELAY + VOTING_PERIOD + 1);

        // Don't cast enough votes for quorum
        vm.prank(voter3); // Only small voter
        governance.castVote(proposalId, 1);

        vm.prank(executor);
        vm.expectRevert();
        governance.execute(proposalId);
    }

    function testCancelProposal() public {
        uint256 proposalId = _createTestProposal();

        vm.prank(proposer);
        governance.cancel(proposalId);

        (, , , , , , bool canceled) = governance.proposals(proposalId);
        assertTrue(canceled);
    }

    function testCancelProposalByNonProposer() public {
        uint256 proposalId = _createTestProposal();

        vm.prank(voter1);
        vm.expectRevert();
        governance.cancel(proposalId);
    }

    function testGetVotingPower() public {
        uint256 votingPower = governance.getVotingPower(voter1);
        assertEq(votingPower, token.balanceOf(voter1));
    }

    function testHasVoted() public {
        uint256 proposalId = _createTestProposal();
        vm.warp(block.timestamp + VOTING_DELAY + 1);

        assertFalse(governance.hasVoted(proposalId, voter1));

        vm.prank(voter1);
        governance.castVote(proposalId, 1);

        assertTrue(governance.hasVoted(proposalId, voter1));
    }

    function testStateTransitions() public {
        uint256 proposalId = _createTestProposal();

        // Initially pending
        assertEq(uint256(governance.state(proposalId)), uint256(Governance.ProposalState.Pending));

        // After voting delay
        vm.warp(block.timestamp + VOTING_DELAY + 1);
        assertEq(uint256(governance.state(proposalId)), uint256(Governance.ProposalState.Active));

        // After voting period
        vm.warp(block.timestamp + VOTING_PERIOD + 1);
        assertEq(uint256(governance.state(proposalId)), uint256(Governance.ProposalState.Succeeded));
    }

    function testQuorumReached() public {
        uint256 proposalId = _createTestProposal();
        vm.warp(block.timestamp + VOTING_DELAY + 1);

        // Initially no quorum
        assertFalse(governance.quorumReached(proposalId));

        // Cast enough votes for quorum
        vm.prank(voter2);
        governance.castVote(proposalId, 1);

        assertTrue(governance.quorumReached(proposalId));
    }

    function testVoteSucceeded() public {
        uint256 proposalId = _createTestProposal();
        vm.warp(block.timestamp + VOTING_DELAY + 1);

        // Initially not succeeded
        assertFalse(governance.voteSucceeded(proposalId));

        // Cast for votes
        vm.prank(voter1);
        governance.castVote(proposalId, 1);

        vm.prank(voter2);
        governance.castVote(proposalId, 1);

        // Should succeed if for > against
        (, uint256 forVotes, uint256 againstVotes) = governance.proposalVotes(proposalId);
        if (forVotes > againstVotes) {
            assertTrue(governance.voteSucceeded(proposalId));
        }
    }

    function testPauseFunctionality() public {
        governance.pause();

        string memory description = "Paused proposal";
        address[] memory targets = new address[](0);
        bytes[] memory calldatas = new bytes[](0);

        vm.prank(proposer);
        vm.expectRevert();
        governance.propose(targets, calldatas, description);

        governance.unpause();

        vm.prank(proposer);
        governance.propose(targets, calldatas, description); // Should work now
    }

    function testAccessControl() public {
        vm.prank(voter1);
        vm.expectRevert();
        governance.setVotingPeriod(10 days);

        vm.prank(voter1);
        vm.expectRevert();
        governance.setExecutor(voter2);
    }

    function testEvents() public {
        string memory description = "Event test proposal";
        address[] memory targets = new address[](0);
        bytes[] memory calldatas = new bytes[](0);

        // Test ProposalCreated event
        vm.expectEmit(true, true, false, false);
        emit Governance.ProposalCreated(1, proposer, description);
        vm.prank(proposer);
        uint256 proposalId = governance.propose(targets, calldatas, description);

        // Test VoteCast event
        vm.warp(block.timestamp + VOTING_DELAY + 1);
        vm.expectEmit(true, true, false, false);
        emit Governance.VoteCast(proposalId, voter1, true, token.balanceOf(voter1));
        vm.prank(voter1);
        governance.castVote(proposalId, 1);
    }

    function _createTestProposal() internal returns (uint256) {
        string memory description = "Test proposal to change voting period";
        address[] memory targets = new address[](1);
        uint256[] memory values = new uint256[](1);
        bytes[] memory calldatas = new bytes[](1);

        targets[0] = address(governance);
        values[0] = 0;
        calldatas[0] = abi.encodeWithSignature("setVotingPeriod(uint256)", 10 days);

        vm.prank(proposer);
        return governance.propose(targets, values, calldatas, description);
    }
}