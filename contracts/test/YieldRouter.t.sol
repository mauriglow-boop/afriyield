// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/YieldRouter.sol";

/**
 * @title YieldRouterTest
 * @dev Test suite for YieldRouter contract
 */
contract YieldRouterTest is Test {
    YieldRouter public router;
    address public vault;
    address public aiBot;
    
    function setUp() public {
        vault = address(0xAAAA);
        aiBot = address(0xBBBB);
        
        router = new YieldRouter(vault);
        router.grantRole(keccak256("AI_BOT_ROLE"), aiBot);
    }
    
    function testDefaultAllocation() public {
        YieldRouter.Allocation memory alloc = router.getAllocation();
        assertEq(alloc.staking, 6000);
        assertEq(alloc.lending, 3000);
        assertEq(alloc.lp, 1000);
    }
    
    function testUpdateAllocation() public {
        vm.prank(aiBot);
        router.updateAllocation(5000, 3500, 1500);
        
        YieldRouter.Allocation memory alloc = router.getAllocation();
        assertEq(alloc.staking, 5000);
        assertEq(alloc.lending, 3500);
        assertEq(alloc.lp, 1500);
    }
}
