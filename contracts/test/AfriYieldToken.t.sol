// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/AfriYieldToken.sol";
import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/**
 * @title AfriYieldTokenTest
 * @dev Comprehensive test suite for AfriYieldToken contract
 */
contract AfriYieldTokenTest is Test {
    AfriYieldToken public token;
    address public owner;
    address public user1;
    address public user2;
    address public feeCollector;
    address public stakingContract;

    uint256 constant INITIAL_SUPPLY = 1_000_000_000 * 10**18; // 1B tokens
    uint256 constant FEE_RATE = 50; // 0.5%

    function setUp() public {
        owner = address(this);
        user1 = address(0x1111);
        user2 = address(0x2222);
        feeCollector = address(0x3333);
        stakingContract = address(0x4444);

        token = new AfriYieldToken();

        // Fund test users
        vm.deal(user1, 100 ether);
        vm.deal(user2, 100 ether);
        vm.deal(feeCollector, 100 ether);

        // Mint initial tokens to owner
        token.mint(owner, INITIAL_SUPPLY);
    }

    function testInitialSetup() public {
        assertEq(token.name(), "AfriYield Chain");
        assertEq(token.symbol(), "AYC");
        assertEq(token.decimals(), 18);
        assertEq(token.totalSupply(), INITIAL_SUPPLY);
        assertEq(token.balanceOf(owner), INITIAL_SUPPLY);
    }

    function testMinting() public {
        uint256 mintAmount = 1000 * 10**18;

        token.mint(user1, mintAmount);

        assertEq(token.balanceOf(user1), mintAmount);
        assertEq(token.totalSupply(), INITIAL_SUPPLY + mintAmount);
    }

    function testMintingAccessControl() public {
        uint256 mintAmount = 1000 * 10**18;

        vm.prank(user1);
        vm.expectRevert();
        token.mint(user2, mintAmount);
    }

    function testBurning() public {
        uint256 burnAmount = 1000 * 10**18;

        token.burn(burnAmount);

        assertEq(token.balanceOf(owner), INITIAL_SUPPLY - burnAmount);
        assertEq(token.totalSupply(), INITIAL_SUPPLY - burnAmount);
    }

    function testBurningFrom() public {
        uint256 burnAmount = 500 * 10**18;

        token.transfer(user1, burnAmount * 2);
        token.burnFrom(user1, burnAmount);

        assertEq(token.balanceOf(user1), burnAmount);
        assertEq(token.totalSupply(), INITIAL_SUPPLY - burnAmount);
    }

    function testTransferBasic() public {
        uint256 transferAmount = 1000 * 10**18;

        token.transfer(user1, transferAmount);

        assertEq(token.balanceOf(user1), transferAmount);
        assertEq(token.balanceOf(owner), INITIAL_SUPPLY - transferAmount);
    }

    function testVotingPower() public {
        uint256 stakeAmount = 10000 * 10**18;

        // Transfer tokens to user
        token.transfer(user1, stakeAmount);

        // Check voting power (should equal balance for basic ERC20)
        uint256 votingPower = token.getVotingPower(user1);
        assertEq(votingPower, stakeAmount);
    }

    function testFeeDiscountTiers() public {
        uint256 bronzeAmount = 1000 * 10**18;
        uint256 silverAmount = 10000 * 10**18;
        uint256 goldAmount = 50000 * 10**18;

        // Transfer tokens to users for testing tier thresholds
        token.transfer(user1, bronzeAmount);
        token.transfer(user2, silverAmount);

        // Check fee discounts
        uint256 discount1 = token.getFeeDiscount(user1);
        uint256 discount2 = token.getFeeDiscount(user2);
        
        assertEq(discount1, token.BRONZE_DISCOUNT());
        assertEq(discount2, token.SILVER_DISCOUNT());
    }

    function testPauseFunctionality() public {
        // Pause the contract
        token.pause();

        vm.expectRevert();
        token.transfer(user1, 1000 * 10**18);

        // Unpause
        token.unpause();
        token.transfer(user1, 1000 * 10**18);
        assertEq(token.balanceOf(user1), 1000 * 10**18);
    }

    function testAccessControlPause() public {
        vm.prank(user1);
        vm.expectRevert();
        token.pause();
    }

    function testMaxSupply() public {
        uint256 maxSupply = token.MAX_SUPPLY();

        // Try to mint beyond max supply
        vm.expectRevert();
        token.mint(user1, maxSupply - INITIAL_SUPPLY + 1);
    }

    function testZeroAddressProtection() public {
        vm.expectRevert();
        token.transfer(address(0), 1000 * 10**18);

        vm.expectRevert();
        token.mint(address(0), 1000 * 10**18);
    }

    function testInsufficientBalance() public {
        vm.prank(user1);
        vm.expectRevert();
        token.transfer(user2, 1000 * 10**18);
    }

    function testApproveAndTransferFrom() public {
        uint256 approveAmount = 5000 * 10**18;
        uint256 transferAmount = 3000 * 10**18;

        // Approve user1 to spend owner's tokens
        token.approve(user1, approveAmount);

        // Transfer from owner to user2 via user1
        vm.prank(user1);
        token.transferFrom(owner, user2, transferAmount);

        assertEq(token.balanceOf(user2), transferAmount);
        assertEq(token.allowance(owner, user1), approveAmount - transferAmount);
    }

    function testEvents() public {
        uint256 mintAmount = 1000 * 10**18;
        uint256 transferAmount = 500 * 10**18;

        // Test Transfer event
        vm.expectEmit(true, true, false, true);
        emit IERC20.Transfer(address(0), user1, mintAmount);
        token.mint(user1, mintAmount);

        // Test Transfer event on regular transfer
        vm.expectEmit(true, true, false, true);
        emit IERC20.Transfer(owner, user2, transferAmount);
        token.transfer(user2, transferAmount);
    }
}