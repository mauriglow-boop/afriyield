// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "./AfriYieldToken.sol";

interface IUniswapV2Router {
    function WETH() external pure returns (address);
    function getAmountsOut(uint256 amountIn, address[] calldata path) external view returns (uint256[] memory amounts);
    function swapExactETHForTokens(uint256 amountOutMin, address[] calldata path, address to, uint256 deadline)
        external
        payable
        returns (uint256[] memory amounts);
}

/**
 * @title Buyback & Burn Mechanism
 * @dev Automated token buyback and burn system
 */
contract BuybackBurn is AccessControl, ReentrancyGuard, Pausable, UUPSUpgradeable, Initializable {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant EXECUTOR_ROLE = keccak256("EXECUTOR_ROLE");

    AfriYieldToken public aycToken;

    // Buyback parameters
    uint256 public buybackPercentage = 5000; // 50% in basis points
    uint256 public burnPercentage = 10000;   // 100% of bought tokens burned
    uint256 public minBuybackAmount = 1000 * 10**18; // Minimum 1000 AYC

    // Revenue tracking
    uint256 public totalRevenueCollected;
    uint256 public totalRevenueProcessed;
    uint256 public totalTokensBurned;
    uint256 public lastBuybackTime;
    uint256 public minOutputAmount = 1000 * 10**18;

    // DEX interface for swap execution
    address public dexRouter; // Uniswap V2/V3 router
    address public weth; // Wrapped native asset for router swaps

    // Events
    event RevenueReceived(address indexed sender, uint256 amount);
    event BuybackExecuted(uint256 revenueUsed, uint256 tokensBought, uint256 tokensBurned);
    event ParametersUpdated(uint256 buybackPercentage, uint256 burnPercentage);
    event TokensBurned(uint256 tokensBought, uint256 tokensBurned);
    event DEXRouterUpdated(address indexed newRouter);
    event MinOutputAmountUpdated(uint256 newAmount);
    event EmergencyWithdrawal(address indexed recipient, uint256 amount);

    constructor() {
        _disableInitializers();
    }

    function initialize(address _aycToken, address _dexRouter) external initializer {
        require(_aycToken != address(0), "BuybackBurn: AYC token is zero address");
        require(_dexRouter != address(0), "BuybackBurn: DEX router is zero address");

        aycToken = AfriYieldToken(_aycToken);
        dexRouter = _dexRouter;
        weth = IUniswapV2Router(_dexRouter).WETH();

        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(EXECUTOR_ROLE, msg.sender);
    }

    function _authorizeUpgrade(address newImplementation) internal override onlyRole(ADMIN_ROLE) {}

    /**
     * @dev Receive revenue from protocol fees
     */
    function receiveRevenue() external payable {
        require(msg.value > 0, "BuybackBurn: No revenue received");
        totalRevenueCollected += msg.value;
        totalRevenueProcessed += msg.value;
        emit RevenueReceived(msg.sender, msg.value);
    }

    /**
     * @dev Execute buyback and burn (only executor role)
     */
    function executeBuyback() external nonReentrant whenNotPaused onlyRole(EXECUTOR_ROLE) {
        uint256 revenue = address(this).balance;
        require(revenue >= minBuybackAmount, "BuybackBurn: Insufficient revenue for buyback");

        // Calculate buyback amount (50% of revenue)
        uint256 buybackAmount = (revenue * buybackPercentage) / 10000;

        require(dexRouter != address(0), "BuybackBurn: DEX router not configured");
        require(weth != address(0), "BuybackBurn: WETH address not configured");

        address[] memory path = new address[](2);
        path[0] = weth;
        path[1] = address(aycToken);

        uint256 minTokensOut = _getMinimumTokensOut(buybackAmount, path);
        uint256[] memory amounts = IUniswapV2Router(dexRouter).swapExactETHForTokens{
            value: buybackAmount
        }(
            minTokensOut,
            path,
            address(this),
            block.timestamp + 300
        );

        uint256 tokensToBuy = amounts[amounts.length - 1];
        uint256 tokensToBurn = (tokensToBuy * burnPercentage) / 10000;
        aycToken.burn(address(this), tokensToBurn);

        totalTokensBurned += tokensToBurn;
        lastBuybackTime = block.timestamp;

        emit BuybackExecuted(buybackAmount, tokensToBuy, tokensToBurn);
    }

    /**
     * @dev Calculate tokens that can be bought with given ETH amount
     * Simplified calculation - would use DEX price feed in production
     */
    function calculateTokensForETH(uint256 ethAmount) public view returns (uint256) {
        if (dexRouter == address(0) || weth == address(0)) {
            return 0;
        }

        address[] memory path = new address[](2);
        path[0] = weth;
        path[1] = address(aycToken);

        uint256[] memory amounts = IUniswapV2Router(dexRouter).getAmountsOut(ethAmount, path);
        return amounts[amounts.length - 1];
    }

    function _getMinimumTokensOut(uint256 ethAmount, address[] memory path) internal view returns (uint256) {
        uint256[] memory amounts = IUniswapV2Router(dexRouter).getAmountsOut(ethAmount, path);
        uint256 estimated = amounts[amounts.length - 1];
        // set a conservative 95% slippage floor
        return (estimated * 9500) / 10000;
    }

    /**
     * @dev Update buyback parameters (only admin)
     */
    function updateParameters(
        uint256 _buybackPercentage,
        uint256 _burnPercentage,
        uint256 _minBuybackAmount
    ) external onlyRole(ADMIN_ROLE) {
        require(_buybackPercentage <= 10000, "BuybackBurn: Invalid buyback percentage");
        require(_burnPercentage <= 10000, "BuybackBurn: Invalid burn percentage");

        buybackPercentage = _buybackPercentage;
        burnPercentage = _burnPercentage;
        minBuybackAmount = _minBuybackAmount;

        emit ParametersUpdated(_buybackPercentage, _burnPercentage);
    }

    /**
     * @dev Update DEX router address (only admin)
     */
    function updateDexRouter(address _dexRouter) external onlyRole(ADMIN_ROLE) {
        require(_dexRouter != address(0), "BuybackBurn: Invalid DEX router");
        dexRouter = _dexRouter;
        emit DEXRouterUpdated(_dexRouter);
    }

    /**
     * @dev Set DEX router (only admin) - alias for updateDexRouter
     */
    function setDEXRouter(address _dexRouter) external onlyRole(ADMIN_ROLE) {
        require(_dexRouter != address(0), "BuybackBurn: Invalid DEX router");
        dexRouter = _dexRouter;
        emit DEXRouterUpdated(_dexRouter);
    }

    /**
     * @dev Set minimum output amount for slippage protection (only admin)
     */
    function setMinOutputAmount(uint256 _amount) external onlyRole(ADMIN_ROLE) {
        require(_amount > 0, "BuybackBurn: Invalid amount");
        minOutputAmount = _amount;
        emit MinOutputAmountUpdated(_amount);
    }

    /**
     * @dev Get buyback statistics
     */
    function getBuybackStats() external view returns (
        uint256 revenueCollected,
        uint256 tokensBurned,
        uint256 lastBuyback
    ) {
        return (
            totalRevenueCollected,
            totalTokensBurned,
            lastBuybackTime
        );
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
     * @dev Allow contract to receive ETH
     */
    receive() external payable {
        totalRevenueProcessed += msg.value;
        emit RevenueReceived(msg.sender, msg.value);
    }

    /**
     * @dev Emergency withdraw (only admin)
     */
    function emergencyWithdraw(address payable _recipient, uint256 _amount) external onlyRole(ADMIN_ROLE) nonReentrant {
        require(_recipient != address(0), "BuybackBurn: Invalid recipient");
        require(_amount > 0, "BuybackBurn: Amount must be > 0");
        require(_amount <= address(this).balance, "BuybackBurn: Insufficient balance");
        
        (bool success, ) = _recipient.call{value: _amount}("");
        require(success, "BuybackBurn: Emergency withdrawal failed");
        
        emit EmergencyWithdrawal(_recipient, _amount);
    }
}