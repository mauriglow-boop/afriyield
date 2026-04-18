// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/RiskManager.sol";

/**
 * @title RiskManagerTest
 * @dev Test suite for RiskManager contract
 */
contract RiskManagerTest is Test {
    RiskManager public riskManager;
    address public strategy;
    
    function setUp() public {
        riskManager = new RiskManager();
        strategy = address(0xAAAA);
    }
    
    function testValidAllocation() public {
        (bool isValid, ) = riskManager.validateAllocation(6000, 3000, 1000);
        assertTrue(isValid);
    }
    
    function testHighLendingRatioFails() public {
        (bool isValid, string memory reason) = riskManager.validateAllocation(6000, 4500, 1500);
        assertFalse(isValid);
        assertEq(reason, "Lending ratio too high");
    }
    
    function testCheckLiquidationRiskSafe() public {
        bool atRisk = riskManager.checkLiquidationRisk(2 ether, 1 ether);
        assertFalse(atRisk);
    }
}
