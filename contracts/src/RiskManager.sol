// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

interface IVault {
    function accrueYield(uint256 amount) external;
}

/**
 * @title RiskManager
 * @dev Manages risk parameters and validates allocations to prevent liquidations
 */
contract RiskManager is AccessControl {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant VALIDATOR_ROLE = keccak256("VALIDATOR_ROLE");
    
    // Risk parameters (in basis points)
    uint256 public maxLendingRatio = 3000; // 30%
    uint256 public maxLPRatio = 1000; // 10%
    uint256 public maxSinglePositionRatio = 5000; // 50%
    
    // Collateral requirements
    uint256 public minHealthFactor = 15000; // 1.5x
    
    // Strategy risk levels
    mapping(address => uint256) public strategyRiskLevel;
    
    event RiskParametersUpdated(uint256 lending, uint256 lp, uint256 position);
    event HealthFactorUpdated(uint256 newFactor);
    event AllocationValidated(bool isValid, string reason);
    event StrategyRiskUpdated(address indexed strategy, uint256 riskLevel);
    
    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "RiskManager: Not admin");
        _;
    }
    
    constructor() {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(VALIDATOR_ROLE, msg.sender);
    }
    
    /**
     * @dev Validate allocation against risk parameters
     */
    function validateAllocation(
        uint256 _staking,
        uint256 _lending,
        uint256 _lp
    ) external view returns (bool, string memory) {
        require(_staking + _lending + _lp == 10000, "RiskManager: Invalid allocation");
        
        if (_lending > maxLendingRatio) {
            return (false, "Lending ratio too high");
        }
        
        if (_lp > maxLPRatio) {
            return (false, "LP ratio too high");
        }
        
        if (_staking > maxSinglePositionRatio) {
            return (false, "Staking position too large");
        }
        
        return (true, "Valid allocation");
    }
    
    /**
     * @dev Check if position would trigger liquidation
     */
    function checkLiquidationRisk(
        uint256 _totalAssets,
        uint256 _borrowedAmount
    ) external view returns (bool) {
        if (_borrowedAmount == 0) return false;
        
        // Health factor = collateral / borrowed
        // If health factor < 1.5, position at risk
        uint256 healthFactor = (_totalAssets * 10000) / _borrowedAmount;
        return healthFactor < minHealthFactor;
    }
    
    /**
     * @dev Set max lending ratio (admin only)
     */
    function setMaxLendingRatio(uint256 _ratio) external onlyAdmin {
        require(_ratio > 0 && _ratio <= 5000, "RiskManager: Invalid ratio");
        maxLendingRatio = _ratio;
    }
    
    /**
     * @dev Set max LP ratio (admin only)
     */
    function setMaxLPRatio(uint256 _ratio) external onlyAdmin {
        require(_ratio > 0 && _ratio <= 3000, "RiskManager: Invalid ratio");
        maxLPRatio = _ratio;
    }
    
    /**
     * @dev Set min health factor (admin only)
     */
    function setMinHealthFactor(uint256 _factor) external onlyAdmin {
        require(_factor >= 10000, "RiskManager: Health factor too low");
        minHealthFactor = _factor;
    }
    
    /**
     * @dev Set strategy risk level (admin only)
     */
    function setStrategyRisk(address _strategy, uint256 _riskLevel) external onlyAdmin {
        require(_strategy != address(0), "RiskManager: Strategy is zero address");
        require(_riskLevel >= 1 && _riskLevel <= 5, "RiskManager: Invalid risk level");
        strategyRiskLevel[_strategy] = _riskLevel;
        emit StrategyRiskUpdated(_strategy, _riskLevel);
    }
}
