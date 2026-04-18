// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/Bridge.sol";
import "../src/WrappedAFRI.sol";

contract BridgeIntegrationTest is Test {
    Bridge public bridge;
    WrappedAFRI public wrapped;
    address public user;

    function setUp() public {
        wrapped = new WrappedAFRI();
        bridge = new Bridge(IWrappedToken(address(wrapped)));

        // Grant bridge minter/burner roles
        wrapped.grantRole(wrapped.MINTER_ROLE(), address(bridge));
        wrapped.grantRole(wrapped.BURNER_ROLE(), address(bridge));

        user = address(0xBEEF);
        vm.deal(user, 10 ether);
    }

    function testFullBridgeCycle() public {
        // Bridge in: deposit ETH, get wrapped
        vm.prank(user);
        bridge.depositETH{value: 1 ether}(user);

        assertEq(wrapped.balanceOf(user), 1 ether);
        assertEq(bridge.lockedNative(user), 1 ether);

        // Bridge out: redeem wrapped, get ETH back
        vm.prank(user);
        bridge.redeemNative(1 ether);

        assertEq(wrapped.balanceOf(user), 0);
        assertEq(bridge.lockedNative(user), 0);
        assertEq(user.balance, 10 ether); // back to original
    }

    function testMultipleUsers() public {
        address user2 = address(0xCAFE);
        vm.deal(user2, 5 ether);

        // User 1 deposits
        vm.prank(user);
        bridge.depositETH{value: 1 ether}(user);

        // User 2 deposits
        vm.prank(user2);
        bridge.depositETH{value: 2 ether}(user2);

        assertEq(wrapped.balanceOf(user), 1 ether);
        assertEq(wrapped.balanceOf(user2), 2 ether);
        assertEq(bridge.lockedNative(user), 1 ether);
        assertEq(bridge.lockedNative(user2), 2 ether);
    }

    function testPauseDuringOperation() public {
        vm.prank(user);
        bridge.depositETH{value: 1 ether}(user);

        // Pause bridge
        vm.prank(address(this));
        bridge.pause();

        // Try to redeem - should fail
        vm.prank(user);
        vm.expectRevert(bytes("Bridge: paused"));
        bridge.redeemNative(1 ether);

        // Unpause and redeem
        vm.prank(address(this));
        bridge.unpause();

        vm.prank(user);
        bridge.redeemNative(1 ether);

        assertEq(wrapped.balanceOf(user), 0);
    }
}