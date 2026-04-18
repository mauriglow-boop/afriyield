// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/Bridge.sol";
import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

contract MockWrappedToken is ERC20 {
    constructor() ERC20("WrappedAFRI", "wAFRI") {}

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }

    function burn(address from, uint256 amount) external {
        _burn(from, amount);
    }
}

contract BridgeTest is Test {
    Bridge public bridge;
    MockWrappedToken public wrapped;
    address public user;

    function setUp() public {
        wrapped = new MockWrappedToken();
        bridge = new Bridge(IWrappedToken(address(wrapped)));

        user = address(0xBEEF);
        vm.deal(user, 10 ether);
    }

    function testDepositETH() public {
        vm.prank(user);
        bridge.depositETH{value: 1 ether}(user);

        assertEq(bridge.lockedNative(user), 1 ether);
        assertEq(wrapped.balanceOf(user), 1 ether);
    }

    function testRedeemNative() public {
        vm.prank(user);
        bridge.depositETH{value: 1 ether}(user);

        vm.startPrank(user);
        bridge.redeemNative(1 ether);
        vm.stopPrank();

        assertEq(bridge.lockedNative(user), 0);
        assertEq(wrapped.balanceOf(user), 0);
        assertEq(user.balance, 10 ether); // starts 10, back to 10 (minus gas internal)
    }

    function testPauseUnpause() public {
        vm.prank(address(this));
        bridge.pause();
        vm.expectRevert(bytes("Bridge: paused"));
        vm.prank(user);
        bridge.depositETH{value: 0.5 ether}(user);

        vm.prank(address(this));
        bridge.unpause();
        vm.prank(user);
        bridge.depositETH{value: 0.5 ether}(user);

        assertEq(bridge.lockedNative(user), 0.5 ether);
    }
}
