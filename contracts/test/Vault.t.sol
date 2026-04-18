// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/Vault.sol";
import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/**
 * @title VaultTest
 * @dev Test suite for Vault contract
 */
contract VaultTest is Test {
    Vault public vault;
    address public treasury;
    address public user1;
    address public user2;
    address public strategy;
    
    function setUp() public {
        treasury = address(0xDEAD);
        user1 = address(0x1111);
        user2 = address(0x2222);
        strategy = address(0x3333);
        
        vault = new Vault(treasury);
        
        // Grant strategy role
        vm.prank(address(this));
        vault.grantStrategyRole(strategy);
        
        // Fund users
        vm.deal(user1, 100 ether);
        vm.deal(user2, 50 ether);
        vm.deal(strategy, 100 ether);
    }
    
    function testDepositBasic() public {
        uint256 depositAmount = 10 ether;
        
        vm.prank(user1);
        vault.deposit{value: depositAmount}();
        
        assertEq(vault.balanceOf(user1), depositAmount);
        assertEq(vault.totalSupply(), depositAmount);
        assertEq(vault.totalDeposits(), depositAmount);
    }
    
    function testDepositMultipleUsers() public {
        uint256 deposit1 = 10 ether;
        uint256 deposit2 = 20 ether;
        
        vm.prank(user1);
        vault.deposit{value: deposit1}();
        
        vm.prank(user2);
        vault.deposit{value: deposit2}();
        
        assertEq(vault.balanceOf(user1), deposit1);
        assertEq(vault.balanceOf(user2), deposit2);
        assertEq(vault.totalDeposits(), deposit1 + deposit2);
    }
    
    function testWithdrawBasic() public {
        uint256 depositAmount = 10 ether;
        
        vm.prank(user1);
        vault.deposit{value: depositAmount}();
        
        uint256 sharesReceived = vault.balanceOf(user1);
        
        vm.prank(user1);
        vault.withdraw(sharesReceived);
        
        assertEq(vault.balanceOf(user1), 0);
    }
}
