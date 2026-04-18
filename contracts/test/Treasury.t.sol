// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/Treasury.sol";

/**
 * @title TreasuryTest
 * @dev Test suite for Treasury contract
 */
contract TreasuryTest is Test {
    Treasury public treasury;
    address public beneficiary1;
    address public beneficiary2;
    address public collector;
    
    function setUp() public {
        beneficiary1 = address(0x1111);
        beneficiary2 = address(0x2222);
        collector = address(0x3333);
        
        treasury = new Treasury();
        treasury.grantRole(keccak256("COLLECTOR_ROLE"), collector);
    }
    
    function testCollectFees() public {
        uint256 feeAmount = 10 ether;
        
        vm.prank(collector);
        treasury.collectFees{value: feeAmount}("performance");
        
        assertEq(treasury.totalFeesCollected(), feeAmount);
    }
    
    function testAddBeneficiary() public {
        treasury.addBeneficiary(beneficiary1, 5000);
        
        (, uint256 percentage, ) = treasury.beneficiaries(beneficiary1);
        assertEq(percentage, 5000);
    }
    
    function testDistributeFunds() public {
        treasury.addBeneficiary(beneficiary1, 6000);
        treasury.addBeneficiary(beneficiary2, 4000);
        
        vm.deal(address(treasury), 10 ether);
        treasury.distributeFunds();
        
        assertEq(beneficiary1.balance, 6 ether);
        assertEq(beneficiary2.balance, 4 ether);
    }
}
