// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts/proxy/utils/Initializable.sol";

/**
 * @title AfriYield Chain Token
 * @dev AYC token with governance, staking, and fee discount features
 * Total Supply: 1,000,000,000 AYC (1 billion)
 */
contract AfriYieldToken is ERC20, AccessControl, Pausable, UUPSUpgradeable, Initializable {
    bytes32 public constant MINTER_ROLE = keccak256("MINTER_ROLE");
    bytes32 public constant BURNER_ROLE = keccak256("BURNER_ROLE");
    bytes32 public constant GOVERNOR_ROLE = keccak256("GOVERNOR_ROLE");

    uint256 public constant MAX_SUPPLY = 1_000_000_000 * 10**18; // 1 billion AYC
    uint256 public constant INITIAL_SUPPLY = 200_000_000 * 10**18; // 200 million for initial distribution

    // Fee discount tiers (in basis points, 100 = 1%)
    uint256 public constant BRONZE_DISCOUNT = 1000; // 10%
    uint256 public constant SILVER_DISCOUNT = 2500; // 25%
    uint256 public constant GOLD_DISCOUNT = 5000;   // 50%

    // Tier thresholds
    uint256 public constant BRONZE_THRESHOLD = 1000 * 10**18;   // 1,000 AYC
    uint256 public constant SILVER_THRESHOLD = 10000 * 10**18;  // 10,000 AYC
    uint256 public constant GOLD_THRESHOLD = 50000 * 10**18;    // 50,000 AYC

    // Governance
    mapping(address => uint256) public votingPower;
    uint256 public totalVotingPower;

    // Events
    event TokensMinted(address indexed to, uint256 amount);
    event TokensBurned(address indexed from, uint256 amount);
    event VotingPowerUpdated(address indexed account, uint256 newPower);

    constructor() ERC20("AfriYield Chain", "AYC") {
        _disableInitializers();
    }

    function initialize(address treasury) external initializer {
        require(treasury != address(0), "AYC: Treasury is zero address");

        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(MINTER_ROLE, msg.sender);
        _grantRole(BURNER_ROLE, msg.sender);
        _grantRole(GOVERNOR_ROLE, msg.sender);

        // Mint initial supply to treasury
        _mint(treasury, INITIAL_SUPPLY);
    }

    function _authorizeUpgrade(address newImplementation) internal override onlyRole(DEFAULT_ADMIN_ROLE) {}

    /**
     * @dev Mint new tokens (only minter role)
     */
    function mint(address to, uint256 amount) external onlyRole(MINTER_ROLE) {
        require(totalSupply() + amount <= MAX_SUPPLY, "AYC: Exceeds max supply");
        _mint(to, amount);
        _updateVotingPower(to);
        emit TokensMinted(to, amount);
    }

    /**
     * @dev Burn tokens (only burner role)
     */
    function burn(address from, uint256 amount) external onlyRole(BURNER_ROLE) {
        _burn(from, amount);
        _updateVotingPower(from);
        emit TokensBurned(from, amount);
    }

    /**
     * @dev Burn tokens from caller's balance
     */
    function burn(uint256 amount) external {
        _burn(msg.sender, amount);
        _updateVotingPower(msg.sender);
        emit TokensBurned(msg.sender, amount);
    }

    /**
     * @dev Burn tokens from an account (requires BURNER_ROLE or caller approval)
     */
    function burnFrom(address account, uint256 amount) external onlyRole(BURNER_ROLE) {
        _burn(account, amount);
        _updateVotingPower(account);
        emit TokensBurned(account, amount);
    }

    /**
     * @dev Override transfer to update voting power
     */
    function transfer(address to, uint256 amount) public override returns (bool) {
        bool result = super.transfer(to, amount);
        _updateVotingPower(msg.sender);
        _updateVotingPower(to);
        return result;
    }

    /**
     * @dev Override transferFrom to update voting power
     */
    function transferFrom(address from, address to, uint256 amount) public override returns (bool) {
        bool result = super.transferFrom(from, to, amount);
        _updateVotingPower(from);
        _updateVotingPower(to);
        return result;
    }

    /**
     * @dev Get fee discount for an account based on AYC balance
     */
    function getFeeDiscount(address account) external view returns (uint256) {
        uint256 balance = balanceOf(account);

        if (balance >= GOLD_THRESHOLD) {
            return GOLD_DISCOUNT;
        } else if (balance >= SILVER_THRESHOLD) {
            return SILVER_DISCOUNT;
        } else if (balance >= BRONZE_THRESHOLD) {
            return BRONZE_DISCOUNT;
        }

        return 0;
    }

    /**
     * @dev Get voting power for an account (1 AYC = 1 vote)
     */
    function getVotingPower(address account) external view returns (uint256) {
        return balanceOf(account);
    }

    /**
     * @dev Internal function to update voting power
     */
    function _updateVotingPower(address account) internal {
        uint256 newPower = balanceOf(account);
        votingPower[account] = newPower;
        emit VotingPowerUpdated(account, newPower);
    }

    /**
     * @dev Emergency pause (only admin)
     */
    function pause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _pause();
    }

    /**
     * @dev Unpause (only admin)
     */
    function unpause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _unpause();
    }

    /**
     * @dev Override _update to check pause status
     */
    function _update(address from, address to, uint256 amount)
        internal
        override(ERC20)
        whenNotPaused
    {
        super._update(from, to, amount);
    }
}