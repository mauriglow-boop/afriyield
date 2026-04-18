// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/StakingPool.sol";
import "../src/AfriYieldToken.sol";

/**
 * @title StakingPoolTest
 * @dev Comprehensive test suite for StakingPool contract
 */
contract StakingPoolTest is Test {
    StakingPool public stakingPool;
    AfriYieldToken public token;

    address public owner;
    address public user1;
    address public user2;
    address public user3;
    address public rewardDistributor;

    uint256 constant INITIAL_REWARDS = 100_000 * 10**18; // 100K tokens
    uint256 constant STAKE_AMOUNT_1 = 10_000 * 10**18;   // 10K tokens
    uint256 constant STAKE_AMOUNT_2 = 25_000 * 10**18;   // 25K tokens
    uint256 constant STAKE_AMOUNT_3 = 5_000 * 10**18;    // 5K tokens

    function setUp() public {
        owner = address(this);
        user1 = address(0x1111);
        user2 = address(0x2222);
        user3 = address(0x3333);
        rewardDistributor = address(0x4444);

        // Deploy token first
        token = new AfriYieldToken();
        token.mint(owner, INITIAL_REWARDS * 10);

        // Deploy staking pool
        stakingPool = new StakingPool(address(token));

        // Setup reward distributor
        stakingPool.setRewardDistributor(rewardDistributor);

        // Fund users with tokens
        token.transfer(user1, STAKE_AMOUNT_1 * 2);
        token.transfer(user2, STAKE_AMOUNT_2 * 2);
        token.transfer(user3, STAKE_AMOUNT_3 * 2);

        // Fund reward distributor
        token.transfer(rewardDistributor, INITIAL_REWARDS);

        // Approve staking pool to spend tokens
        vm.prank(user1);
        token.approve(address(stakingPool), STAKE_AMOUNT_1 * 2);

        vm.prank(user2);
        token.approve(address(stakingPool), STAKE_AMOUNT_2 * 2);

        vm.prank(user3);
        token.approve(address(stakingPool), STAKE_AMOUNT_3 * 2);

        vm.prank(rewardDistributor);
        token.approve(address(stakingPool), INITIAL_REWARDS);
    }

    function testInitialSetup() public {
        assertEq(address(stakingPool.stakingToken()), address(token));
        assertEq(stakingPool.rewardDistributor(), rewardDistributor);
        assertEq(stakingPool.totalStaked(), 0);
        assertEq(stakingPool.rewardRate(), 15e16); // 15% APY in ray (15 * 10^16)
    }

    function testStake() public {
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        (uint256 amount, uint256 stakedAt, uint256 duration, uint256 lastRewardUpdate) = stakingPool.stakes(user1);

        assertEq(amount, STAKE_AMOUNT_1);
        assertEq(stakedAt, block.timestamp);
        assertEq(duration, 0); // Not locked
        assertEq(stakingPool.totalStaked(), STAKE_AMOUNT_1);
        assertEq(token.balanceOf(address(stakingPool)), STAKE_AMOUNT_1);
    }

    function testStakeMultipleUsers() public {
        // User 1 stakes
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // User 2 stakes
        vm.prank(user2);
        stakingPool.stake(STAKE_AMOUNT_2);

        assertEq(stakingPool.totalStaked(), STAKE_AMOUNT_1 + STAKE_AMOUNT_2);

        (uint256 amount1,,,) = stakingPool.stakes(user1);
        (uint256 amount2,,,) = stakingPool.stakes(user2);

        assertEq(amount1, STAKE_AMOUNT_1);
        assertEq(amount2, STAKE_AMOUNT_2);
    }

    function testUnstake() public {
        // Stake first
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        uint256 initialBalance = token.balanceOf(user1);

        // Unstake
        vm.prank(user1);
        stakingPool.unstake(STAKE_AMOUNT_1);

        assertEq(token.balanceOf(user1), initialBalance + STAKE_AMOUNT_1);
        assertEq(stakingPool.totalStaked(), 0);

        (uint256 amount,,,) = stakingPool.stakes(user1);
        assertEq(amount, 0);
    }

    function testPartialUnstake() public {
        // Stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Unstake half
        vm.prank(user1);
        stakingPool.unstake(STAKE_AMOUNT_1 / 2);

        (uint256 amount,,,) = stakingPool.stakes(user1);
        assertEq(amount, STAKE_AMOUNT_1 / 2);
        assertEq(stakingPool.totalStaked(), STAKE_AMOUNT_1 / 2);
    }

    function testCalculateRewards() public {
        // Stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Fast forward 30 days
        vm.warp(block.timestamp + 30 days);

        uint256 expectedRewards = stakingPool.calculateRewards(user1);
        uint256 expectedDailyReward = (STAKE_AMOUNT_1 * 15e16 * 1 days) / (365 days * 1e18);

        // Should have accumulated rewards
        assertGt(expectedRewards, 0);
        assertEq(expectedRewards, expectedDailyReward * 30);
    }

    function testClaimRewards() public {
        // Stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Add rewards to pool
        vm.prank(rewardDistributor);
        stakingPool.addRewards(INITIAL_REWARDS);

        // Fast forward 30 days
        vm.warp(block.timestamp + 30 days);

        uint256 initialBalance = token.balanceOf(user1);
        uint256 expectedRewards = stakingPool.calculateRewards(user1);

        // Claim rewards
        vm.prank(user1);
        stakingPool.claimRewards();

        assertEq(token.balanceOf(user1), initialBalance + expectedRewards);
    }

    function testCompoundRewards() public {
        // Stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Add rewards
        vm.prank(rewardDistributor);
        stakingPool.addRewards(INITIAL_REWARDS);

        // Fast forward and claim rewards
        vm.warp(block.timestamp + 30 days);

        vm.prank(user1);
        stakingPool.claimRewards();

        // Stake rewards
        (uint256 rewards,,,) = stakingPool.stakes(user1);
        vm.prank(user1);
        stakingPool.stake(rewards);

        (uint256 newStake,,,) = stakingPool.stakes(user1);
        assertGt(newStake, STAKE_AMOUNT_1);
    }

    function testEmergencyWithdraw() public {
        // Stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        uint256 initialBalance = token.balanceOf(user1);

        // Emergency withdraw
        vm.prank(user1);
        stakingPool.emergencyWithdraw();

        assertEq(token.balanceOf(user1), initialBalance + STAKE_AMOUNT_1);
        assertEq(stakingPool.totalStaked(), 0);

        (uint256 amount,,,) = stakingPool.stakes(user1);
        assertEq(amount, 0);
    }

    function testPauseFunctionality() public {
        // Stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Pause
        stakingPool.pause();

        // Should not allow staking
        vm.prank(user2);
        vm.expectRevert();
        stakingPool.stake(STAKE_AMOUNT_2);

        // Should not allow unstaking
        vm.prank(user1);
        vm.expectRevert();
        stakingPool.unstake(STAKE_AMOUNT_1);

        // Unpause
        stakingPool.unpause();

        // Should work now
        vm.prank(user2);
        stakingPool.stake(STAKE_AMOUNT_2);
    }

    function testAccessControl() public {
        // Only owner can set reward distributor
        vm.prank(user1);
        vm.expectRevert();
        stakingPool.setRewardDistributor(user2);

        // Only reward distributor can add rewards
        vm.prank(user1);
        vm.expectRevert();
        stakingPool.addRewards(1000 * 10**18);
    }

    function testInsufficientBalance() public {
        vm.prank(user1);
        vm.expectRevert();
        stakingPool.stake(STAKE_AMOUNT_1 * 100); // More than balance
    }

    function testUnstakeMoreThanStaked() public {
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        vm.prank(user1);
        vm.expectRevert();
        stakingPool.unstake(STAKE_AMOUNT_1 * 2);
    }

    function testZeroAmountProtection() public {
        vm.prank(user1);
        vm.expectRevert();
        stakingPool.stake(0);

        vm.prank(user1);
        vm.expectRevert();
        stakingPool.unstake(0);
    }

    function testRewardRateUpdate() public {
        uint256 newRate = 20e16; // 20% APY

        stakingPool.setRewardRate(newRate);
        assertEq(stakingPool.rewardRate(), newRate);
    }

    function testMultipleStakingPeriods() public {
        // First stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Fast forward 10 days
        vm.warp(block.timestamp + 10 days);

        // Second stake
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Should have different staking times for different amounts
        // (This is a simplified test - actual implementation may vary)
        (uint256 amount,,,) = stakingPool.stakes(user1);
        assertEq(amount, STAKE_AMOUNT_1 * 2);
    }

    function testEvents() public {
        // Test Staked event
        vm.expectEmit(true, false, false, true);
        emit StakingPool.Staked(user1, STAKE_AMOUNT_1);
        vm.prank(user1);
        stakingPool.stake(STAKE_AMOUNT_1);

        // Test Unstaked event
        vm.expectEmit(true, false, false, true);
        emit StakingPool.Unstaked(user1, STAKE_AMOUNT_1);
        vm.prank(user1);
        stakingPool.unstake(STAKE_AMOUNT_1);
    }
}