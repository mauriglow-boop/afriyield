// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts/proxy/utils/Initializable.sol";
import "./AfriYieldToken.sol";

/**
 * @title AYC Staking Pool
 * @dev Staking contract for AYC tokens with reward distribution
 */
contract StakingPool is AccessControl, ReentrancyGuard, Pausable, UUPSUpgradeable, Initializable {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant REWARDER_ROLE = keccak256("REWARDER_ROLE");

    AfriYieldToken public aycToken;

    // Staking info
    struct StakeInfo {
        uint256 amount;
        uint256 stakedAt;
        uint256 lastClaimedAt;
        uint256 accumulatedRewards;
    }

    mapping(address => StakeInfo) public stakes;
    mapping(address => bool) public hasStaked;

    // Reward parameters
    uint256 public baseAPY = 1500; // 15% in basis points (100 = 1%)
    uint256 public constant SECONDS_PER_YEAR = 365 * 24 * 60 * 60;
    uint256 public totalStaked;

    // Events
    event Staked(address indexed user, uint256 amount);
    event Unstaked(address indexed user, uint256 amount);
    event RewardsClaimed(address indexed user, uint256 amount);
    event RewardsDistributed(uint256 totalRewards);

    constructor() {
        _disableInitializers();
    }

    function initialize(address _aycToken) external initializer {
        require(_aycToken != address(0), "Staking: AYC token is zero address");

        aycToken = AfriYieldToken(_aycToken);

        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(REWARDER_ROLE, msg.sender);
    }

    function _authorizeUpgrade(address newImplementation) internal override onlyRole(ADMIN_ROLE) {}

    /**
     * @dev Stake AYC tokens
     */
    function stake(uint256 amount) external nonReentrant whenNotPaused {
        require(amount > 0, "Staking: Amount must be > 0");
        require(aycToken.balanceOf(msg.sender) >= amount, "Staking: Insufficient balance");

        // Transfer tokens to contract
        require(aycToken.transferFrom(msg.sender, address(this), amount), "Staking: Transfer failed");

        // Update stake info
        if (!hasStaked[msg.sender]) {
            stakes[msg.sender] = StakeInfo({
                amount: amount,
                stakedAt: block.timestamp,
                lastClaimedAt: block.timestamp,
                accumulatedRewards: 0
            });
            hasStaked[msg.sender] = true;
        } else {
            // Claim any pending rewards before updating stake
            _claimRewards(msg.sender);
            stakes[msg.sender].amount += amount;
        }

        totalStaked += amount;
        emit Staked(msg.sender, amount);
    }

    /**
     * @dev Unstake AYC tokens
     */
    function unstake(uint256 amount) external nonReentrant {
        require(hasStaked[msg.sender], "Staking: No stake found");
        require(amount > 0 && amount <= stakes[msg.sender].amount, "Staking: Invalid unstake amount");

        // Claim rewards before unstaking
        _claimRewards(msg.sender);

        // Update stake
        stakes[msg.sender].amount -= amount;
        totalStaked -= amount;

        // Transfer tokens back
        require(aycToken.transfer(msg.sender, amount), "Staking: Transfer failed");

        // If fully unstaked, reset
        if (stakes[msg.sender].amount == 0) {
            hasStaked[msg.sender] = false;
        }

        emit Unstaked(msg.sender, amount);
    }

    /**
     * @dev Claim accumulated rewards
     */
    function claimRewards() external nonReentrant {
        require(hasStaked[msg.sender], "Staking: No stake found");
        _claimRewards(msg.sender);
    }

    /**
     * @dev Internal function to claim rewards
     */
    function _claimRewards(address user) internal {
        uint256 rewards = calculateRewards(user);
        if (rewards > 0) {
            stakes[user].accumulatedRewards = 0;
            stakes[user].lastClaimedAt = block.timestamp;

            // Mint rewards (requires minter role)
            aycToken.mint(user, rewards);
            emit RewardsClaimed(user, rewards);
        }
    }

    /**
     * @dev Calculate pending rewards for a user
     */
    function calculateRewards(address user) public view returns (uint256) {
        if (!hasStaked[user]) return 0;

        StakeInfo memory stakeInfo = stakes[user];
        uint256 timeElapsed = block.timestamp - stakeInfo.lastClaimedAt;
        uint256 yearlyRewards = (stakeInfo.amount * baseAPY) / 10000; // Convert basis points to percentage
        uint256 rewards = (yearlyRewards * timeElapsed) / SECONDS_PER_YEAR;

        return stakeInfo.accumulatedRewards + rewards;
    }

    /**
     * @dev Get stake info for a user
     */
    function getStakeInfo(address user) external view returns (
        uint256 amount,
        uint256 stakedAt,
        uint256 lastClaimedAt,
        uint256 pendingRewards
    ) {
        StakeInfo memory stakeInfo = stakes[user];
        uint256 pending = calculateRewards(user);

        return (
            stakeInfo.amount,
            stakeInfo.stakedAt,
            stakeInfo.lastClaimedAt,
            pending
        );
    }

    /**
     * @dev Update base APY (only admin)
     */
    function setBaseAPY(uint256 newAPY) external onlyRole(ADMIN_ROLE) {
        require(newAPY <= 5000, "Staking: APY too high"); // Max 50%
        baseAPY = newAPY;
    }

    /**
     * @dev Emergency pause (only admin)
     */
    function pause() external onlyRole(ADMIN_ROLE) {
        _pause();
    }

    /**
     * @dev Unpause (only admin)
     */
    function unpause() external onlyRole(ADMIN_ROLE) {
        _unpause();
    }

    /**
     * @dev Get total staked amount
     */
    function getTotalStaked() external view returns (uint256) {
        return totalStaked;
    }
}