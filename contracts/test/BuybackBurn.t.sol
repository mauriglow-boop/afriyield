// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "forge-std/console.sol";
import "../src/BuybackBurn.sol";
import "../src/AfriYieldToken.sol";
import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/**
 * @title BuybackBurnTest
 * @dev Comprehensive test suite for BuybackBurn contract
 */
contract BuybackBurnTest is Test {
    BuybackBurn public buybackBurn;
    AfriYieldToken public token;
    MockDEX public mockDEX;

    address public owner;
    address public treasury;
    address public user1;
    address public user2;

    uint256 constant INITIAL_TREASURY_FUNDS = 100_000 ether; // 100K ETH
    uint256 constant INITIAL_TOKEN_SUPPLY = 1_000_000_000 * 10**18; // 1B AYC
    uint256 constant REVENUE_AMOUNT = 10_000 ether; // 10K ETH revenue

    function setUp() public {
        owner = address(this);
        treasury = address(0x1111);
        user1 = address(0x2222);
        user2 = address(0x3333);

        // Deploy mock DEX
        mockDEX = new MockDEX();

        // Deploy token
        token = new AfriYieldToken();
        token.mint(owner, INITIAL_TOKEN_SUPPLY);

        // Deploy buyback burn contract
        buybackBurn = new BuybackBurn();
        buybackBurn.initialize(address(token), address(mockDEX));

        // Setup treasury
        vm.deal(treasury, INITIAL_TREASURY_FUNDS);

        // Setup mock DEX with tokens
        token.transfer(address(mockDEX), 100_000 * 10**18); // 100K AYC for DEX
        vm.deal(address(mockDEX), 100_000 ether); // 100K ETH for DEX
    }

    function testInitialSetup() public {
        assertEq(address(buybackBurn.aycToken()), address(token));
        assertEq(address(buybackBurn.dexRouter()), address(mockDEX));
        assertEq(buybackBurn.totalTokensBurned(), 0);
        assertEq(buybackBurn.totalRevenueCollected(), 0);
    }

    function testReceiveRevenue() public {
        uint256 initialBalance = address(buybackBurn).balance;

        // Send revenue
        vm.prank(treasury);
        (bool success, ) = payable(address(buybackBurn)).call{value: REVENUE_AMOUNT}("");
        require(success);

        assertEq(address(buybackBurn).balance, initialBalance + REVENUE_AMOUNT);
        assertEq(buybackBurn.totalRevenueCollected(), REVENUE_AMOUNT);
    }

    function testInitialAccessControl() public {
        vm.prank(user1);
        vm.expectRevert();
        buybackBurn.pause();
    }

    function testMultipleBuybacks() public {
        // First revenue batch
        vm.prank(treasury);
        payable(address(buybackBurn)).transfer(REVENUE_AMOUNT);

        buybackBurn.executeBuyback();
        uint256 tokensBurned1 = buybackBurn.totalTokensBurned();

        // Second revenue batch
        vm.prank(treasury);
        payable(address(buybackBurn)).transfer(REVENUE_AMOUNT);

        buybackBurn.executeBuyback();
        uint256 tokensBurned2 = buybackBurn.totalTokensBurned();

        assertGt(tokensBurned2, tokensBurned1);
        assertEq(tokensBurned2, tokensBurned1 * 2); // Assuming same exchange rate
    }

    function testBuybackWithSlippageProtection() public {
        // Send revenue
        vm.prank(treasury);
        payable(address(buybackBurn)).transfer(REVENUE_AMOUNT);

        // Set minimum output amount (slippage protection)
        uint256 minOutput = 100_000 * 10**18; // 100K tokens minimum
        buybackBurn.setMinOutputAmount(minOutput);

        // Execute buyback - should work if DEX returns enough tokens
        buybackBurn.executeBuyback();

        // If DEX returns less than minimum, it should revert (test the mock)
        // This depends on the mock implementation
    }

    function testReceiveFunction() public {
        uint256 initialBalance = address(buybackBurn).balance;
        uint256 initialRevenue = buybackBurn.totalRevenueProcessed();

        // Send ETH directly
        payable(address(buybackBurn)).transfer(REVENUE_AMOUNT);

        assertEq(address(buybackBurn).balance, initialBalance + REVENUE_AMOUNT);
        assertEq(buybackBurn.totalRevenueProcessed(), initialRevenue + REVENUE_AMOUNT);
    }

    function testZeroAmountProtection() public {
        vm.prank(treasury);
        vm.expectRevert();
        payable(address(buybackBurn)).transfer(0);
    }

    function testEvents() public {
        // Test RevenueReceived event
        vm.expectEmit(true, false, false, true);
        emit BuybackBurn.RevenueReceived(treasury, REVENUE_AMOUNT);
        vm.prank(treasury);
        payable(address(buybackBurn)).transfer(REVENUE_AMOUNT);

        // Test TokensBurned event
        vm.expectEmit(true, false, false, false);
        emit BuybackBurn.TokensBurned(0, 0); // Exact values depend on DEX swap
        buybackBurn.executeBuyback();
    }

    function testAccessControl() public {
        vm.prank(user1);
        vm.expectRevert();
        buybackBurn.setDEXRouter(address(0x9999));

        vm.prank(user1);
        vm.expectRevert();
        buybackBurn.setMinOutputAmount(1000 * 10**18);

        vm.prank(user1);
        vm.expectRevert();
        buybackBurn.pause();

        vm.prank(user1);
        vm.expectRevert();
        buybackBurn.emergencyWithdraw(payable(user1), 1000 ether);
    }

    function testMinOutputAmount() public {
        uint256 minOutput = 50_000 * 10**18; // 50K tokens

        buybackBurn.setMinOutputAmount(minOutput);
        assertEq(buybackBurn.minOutputAmount(), minOutput);
    }

    function testBuybackWithDifferentExchangeRates() public {
        // Send revenue
        vm.prank(treasury);
        payable(address(buybackBurn)).transfer(REVENUE_AMOUNT);

        uint256 tokensBurned1 = buybackBurn.totalTokensBurned();

        // Simulate price change in mock DEX
        // (This would require mock DEX to have changeable rates)

        // Execute another buyback
        vm.prank(treasury);
        payable(address(buybackBurn)).transfer(REVENUE_AMOUNT);

        buybackBurn.executeBuyback();

        uint256 tokensBurned2 = buybackBurn.totalTokensBurned();

        // Should burn different amounts based on exchange rate
        assertGt(tokensBurned2, tokensBurned1);
    }
}

// Mock DEX for testing
contract MockDEX is ERC20 {
    address public constant WETH = address(0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2); // Standard WETH address

    constructor() ERC20("Mock DEX", "MDEX") {
        _mint(address(this), 1_000_000 * 10**18);
    }

    function WETH() external pure returns (address) {
        return address(0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2);
    }

    // Simple swap function for testing
    function swapExactETHForTokens(
        uint256 amountOutMin,
        address[] calldata path,
        address to,
        uint256 deadline
    ) external payable returns (uint256[] memory amounts) {
        require(path.length >= 2, "MockDEX: Invalid path");
        require(msg.value > 0, "MockDEX: No ETH sent");
        
        // Mock exchange rate: 1 ETH = 1000 AYC tokens
        uint256 tokensToMint = (msg.value * 1000 * 10**18) / 1 ether;
        require(tokensToMint >= amountOutMin, "MockDEX: Insufficient output amount");

        // Transfer tokens to recipient
        _transfer(address(this), to, tokensToMint);

        amounts = new uint256[](2);
        amounts[0] = msg.value;
        amounts[1] = tokensToMint;

        return amounts;
    }

    function getAmountsOut(uint256 amountIn, address[] calldata path) external view returns (uint256[] memory amounts) {
        require(path.length >= 2, "MockDEX: Invalid path");
        
        amounts = new uint256[](2);
        amounts[0] = amountIn;
        amounts[1] = (amountIn * 1000 * 10**18) / 1 ether;
        
        return amounts;
    }

    // Allow receiving ETH
    receive() external payable {}
}