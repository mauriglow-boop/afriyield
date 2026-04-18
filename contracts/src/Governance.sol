// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts/proxy/utils/Initializable.sol";
import "./AfriYieldToken.sol";

/**
 * @title AYC Governance
 * @dev Governance contract for protocol parameter voting
 */
contract Governance is AccessControl, ReentrancyGuard, Pausable, UUPSUpgradeable, Initializable {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant PROPOSER_ROLE = keccak256("PROPOSER_ROLE");

    AfriYieldToken public token;
    address public executor;

    // Proposal states
    enum ProposalState {
        Pending,
        Active,
        Succeeded,
        Defeated,
        Executed
    }

    // Proposal structure
    struct Proposal {
        uint256 id;
        address proposer;
        string description;
        bytes[] calldatas;
        address[] targets;
        uint256[] values;
        uint256 startBlock;
        uint256 endBlock;
        uint256 forVotes;
        uint256 againstVotes;
        uint256 abstainVotes;
        bool executed;
        bool canceled;
        mapping(address => bool) hasVoted;
        mapping(address => uint8) support;
    }

    mapping(uint256 => Proposal) public proposals;
    uint256 public proposalCount;

    // Governance parameters
    uint256 public votingPeriod = 7 days;
    uint256 public votingDelay = 1 days;
    uint256 public proposalThreshold = 10000 * 10**18;
    uint256 public quorumPercentage = 10;

    // Events
    event ProposalCreated(uint256 indexed proposalId, address indexed proposer, string description);
    event VoteCast(uint256 indexed proposalId, address indexed voter, bool support, uint256 weight);
    event ProposalExecuted(uint256 indexed proposalId);
    event ProposalCanceled(uint256 indexed proposalId);
    event ExecutorUpdated(address indexed newExecutor);

    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "Governance: Not admin");
        _;
    }

    constructor(address _token) {
        require(_token != address(0), "Governance: Token is zero address");
        token = AfriYieldToken(_token);
        executor = msg.sender;
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(PROPOSER_ROLE, msg.sender);
    }

    function initialize(address _token) external initializer {
        require(_token != address(0), "Governance: Token is zero address");
        token = AfriYieldToken(_token);
        executor = msg.sender;
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(PROPOSER_ROLE, msg.sender);
    }

    function _authorizeUpgrade(address newImplementation) internal override onlyRole(ADMIN_ROLE) {}

    function propose(
        address[] memory targets,
        uint256[] memory values,
        bytes[] memory calldatas,
        string memory description
    ) external whenNotPaused returns (uint256) {
        require(token.balanceOf(msg.sender) >= proposalThreshold, "Governance: Insufficient tokens");
        require(targets.length == calldatas.length && targets.length == values.length, "Governance: Invalid params");
        require(targets.length > 0, "Governance: Empty proposal");

        uint256 proposalId = ++proposalCount;
        Proposal storage proposal = proposals[proposalId];
        proposal.id = proposalId;
        proposal.proposer = msg.sender;
        proposal.description = description;
        proposal.targets = targets;
        proposal.calldatas = calldatas;
        proposal.values = values;
        proposal.startBlock = block.timestamp + votingDelay;
        proposal.endBlock = proposal.startBlock + votingPeriod;
        proposal.executed = false;
        proposal.canceled = false;

        emit ProposalCreated(proposalId, msg.sender, description);
        return proposalId;
    }

    function castVote(uint256 proposalId, uint8 voteType) external {
        require(voteType <= 2, "Governance: Invalid vote type");
        Proposal storage proposal = proposals[proposalId];
        require(proposal.id != 0, "Governance: Proposal does not exist");
        require(!proposal.canceled, "Governance: Proposal canceled");
        require(block.timestamp >= proposal.startBlock, "Governance: Voting not started");
        require(block.timestamp <= proposal.endBlock, "Governance: Voting ended");
        require(!proposal.hasVoted[msg.sender], "Governance: Already voted");

        uint256 weight = token.balanceOf(msg.sender);
        require(weight > 0, "Governance: No voting power");

        proposal.hasVoted[msg.sender] = true;
        proposal.support[msg.sender] = voteType;

        if (voteType == 0) {
            proposal.againstVotes += weight;
        } else if (voteType == 1) {
            proposal.forVotes += weight;
        } else {
            proposal.abstainVotes += weight;
        }

        emit VoteCast(proposalId, msg.sender, voteType == 1, weight);
    }

    function execute(uint256 proposalId) external nonReentrant {
        require(msg.sender == executor || hasRole(ADMIN_ROLE, msg.sender), "Governance: Not executor");
        Proposal storage proposal = proposals[proposalId];
        require(proposal.id != 0, "Governance: Proposal does not exist");
        require(!proposal.executed, "Governance: Already executed");
        require(!proposal.canceled, "Governance: Proposal canceled");
        require(block.timestamp > proposal.endBlock, "Governance: Voting not ended");
        require(proposal.forVotes > proposal.againstVotes, "Governance: Proposal defeated");
        require(quorumReached(proposalId), "Governance: Quorum not reached");

        proposal.executed = true;

        for (uint256 i = 0; i < proposal.targets.length; i++) {
            (bool success,) = proposal.targets[i].call{value: proposal.values[i]}(proposal.calldatas[i]);
            require(success, "Governance: Execution failed");
        }

        emit ProposalExecuted(proposalId);
    }

    function cancel(uint256 proposalId) external {
        Proposal storage proposal = proposals[proposalId];
        require(proposal.id != 0, "Governance: Proposal does not exist");
        require(msg.sender == proposal.proposer || hasRole(ADMIN_ROLE, msg.sender), "Governance: Not authorized");
        require(!proposal.executed, "Governance: Already executed");
        require(!proposal.canceled, "Governance: Already canceled");

        proposal.canceled = true;
        emit ProposalCanceled(proposalId);
    }

    function getVotingPower(address _voter) external view returns (uint256) {
        return token.balanceOf(_voter);
    }

    function hasVoted(uint256 proposalId, address _voter) external view returns (bool) {
        return proposals[proposalId].hasVoted[_voter];
    }

    function state(uint256 proposalId) external view returns (ProposalState) {
        Proposal storage proposal = proposals[proposalId];
        require(proposal.id != 0, "Governance: Proposal does not exist");

        if (proposal.canceled) {
            return ProposalState.Defeated;
        } else if (block.timestamp <= proposal.startBlock) {
            return ProposalState.Pending;
        } else if (block.timestamp <= proposal.endBlock) {
            return ProposalState.Active;
        } else if (proposal.executed) {
            return ProposalState.Executed;
        } else if (proposal.forVotes > proposal.againstVotes && quorumReached(proposalId)) {
            return ProposalState.Succeeded;
        } else {
            return ProposalState.Defeated;
        }
    }

    function quorumReached(uint256 proposalId) public view returns (bool) {
        Proposal storage proposal = proposals[proposalId];
        uint256 totalVotes = proposal.forVotes + proposal.againstVotes + proposal.abstainVotes;
        uint256 totalSupply = token.totalSupply();
        uint256 requiredQuorum = (totalSupply * quorumPercentage) / 100;
        return totalVotes >= requiredQuorum;
    }

    function voteSucceeded(uint256 proposalId) external view returns (bool) {
        Proposal storage proposal = proposals[proposalId];
        return proposal.forVotes > proposal.againstVotes;
    }

    function proposalVotes(uint256 proposalId) external view returns (uint256, uint256, uint256) {
        Proposal storage proposal = proposals[proposalId];
        return (proposal.againstVotes, proposal.forVotes, proposal.abstainVotes);
    }

    function setExecutor(address _executor) external onlyAdmin {
        require(_executor != address(0), "Governance: Invalid executor");
        executor = _executor;
        emit ExecutorUpdated(_executor);
    }

    function setVotingPeriod(uint256 _period) external onlyAdmin {
        require(_period > 0, "Governance: Invalid period");
        votingPeriod = _period;
    }

    function pause() external onlyAdmin {
        _pause();
    }

    function unpause() external onlyAdmin {
        _unpause();
    }

    receive() external payable {}
}
