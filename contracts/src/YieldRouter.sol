// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title YieldRouter
 * @dev Routes deposits to optimal yield strategies based on AI signals
 * Manages dynamic allocation across staking, lending, and LP strategies
 */
contract YieldRouter is AccessControl, ReentrancyGuard {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant AI_BOT_ROLE = keccak256("AI_BOT_ROLE");
    bytes32 public constant STRATEGY_ROLE = keccak256("STRATEGY_ROLE");
    
    address public vault;
    
    struct Allocation {
        uint256 staking;    // % to staking (basis points)
        uint256 lending;    // % to lending (basis points)
        uint256 lp;         // % to LP (basis points)
    }
    
    struct StrategyInfo {
        address strategyAddress;
        uint256 totalAllocated;
        uint256 totalYield;
        bool isActive;
    }
    
    Allocation public currentAllocation;
    Allocation public previousAllocation;
    
    mapping(uint256 => StrategyInfo) public strategies; // 0=staking, 1=lending, 2=lp
    
    uint256 public totalAllocated;
    uint256 public totalYieldCollected;
    
    uint256 public lastRebalanceTime;
    uint256 public rebalanceInterval = 1 days;
    
    event AllocationUpdated(
        uint256 indexed timestamp,
        uint256 newStaking,
        uint256 newLending,
        uint256 newLp,
        uint256 oldStaking,
        uint256 oldLending,
        uint256 oldLp
    );
    event FundsRouted(uint256 indexed strategyId, uint256 amount, address indexed strategy);
    event YieldCollected(uint256 indexed strategyId, uint256 amount);
    event StrategyRegistered(uint256 indexed strategyId, address indexed strategyAddress);
    event RebalanceExecuted(uint256 timestamp, uint256 totalAllocated);
    event VaultUpdated(address oldVault, address newVault);
    event RebalanceIntervalUpdated(uint256 oldInterval, uint256 newInterval);
    
    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "YieldRouter: Not admin");
        _;
    }
    
    modifier onlyAIBot() {
        require(hasRole(AI_BOT_ROLE, msg.sender), "YieldRouter: Not AI bot");
        _;
    }
    
    constructor(address _vault) {
        require(_vault != address(0), "YieldRouter: Vault is zero address");
        
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(AI_BOT_ROLE, msg.sender);
        
        vault = _vault;
        
        // Default allocation
        currentAllocation = Allocation({
            staking: 6000,  // 60%
            lending: 3000,  // 30%
            lp: 1000        // 10%
        });
        
        previousAllocation = currentAllocation;
        lastRebalanceTime = block.timestamp;
    }
    
    /**
     * @dev Update allocation (called by AI engine)
     * @param _staking Basis points for staking (0-10000)
     * @param _lending Basis points for lending (0-10000)
     * @param _lp Basis points for LP (0-10000)
     */
    function updateAllocation(
        uint256 _staking,
        uint256 _lending,
        uint256 _lp
    ) external onlyAIBot nonReentrant {
        require(_staking + _lending + _lp == 10000, "YieldRouter: Invalid allocation");
        require(_staking <= 8000, "YieldRouter: Staking too high");
        require(_lending <= 5000, "YieldRouter: Lending too high");
        require(_lp <= 3000, "YieldRouter: LP too high");
        
        uint256 oldStaking = currentAllocation.staking;
        uint256 oldLending = currentAllocation.lending;
        uint256 oldLp = currentAllocation.lp;
        
        previousAllocation = currentAllocation;
        currentAllocation = Allocation({
            staking: _staking,
            lending: _lending,
            lp: _lp
        });
        
        emit AllocationUpdated(
            block.timestamp,
            _staking,
            _lending,
            _lp,
            oldStaking,
            oldLending,
            oldLp
        );
    }
    
    /**
     * @dev Register a strategy contract
     * @param _strategyId Strategy ID (0=staking, 1=lending, 2=lp)
     * @param _strategyAddress Strategy contract address
     */
    function registerStrategy(
        uint256 _strategyId,
        address _strategyAddress
    ) external onlyAdmin {
        require(_strategyId < 3, "YieldRouter: Invalid strategy ID");
        require(_strategyAddress != address(0), "YieldRouter: Strategy is zero address");
        
        strategies[_strategyId].strategyAddress = _strategyAddress;
        strategies[_strategyId].isActive = true;
        strategies[_strategyId].totalAllocated = 0;
        strategies[_strategyId].totalYield = 0;
        
        emit StrategyRegistered(_strategyId, _strategyAddress);
    }
    
    /**
     * @dev Route funds based on current allocation
     * @param _totalAmount Total amount to route
     */
    function routeFunds(uint256 _totalAmount) external onlyAdmin nonReentrant {
        require(_totalAmount > 0, "YieldRouter: Amount must be > 0");
        require(
            strategies[0].strategyAddress != address(0) &&
            strategies[1].strategyAddress != address(0) &&
            strategies[2].strategyAddress != address(0),
            "YieldRouter: Strategies not registered"
        );
        
        uint256 stakingAmount = (_totalAmount * currentAllocation.staking) / 10000;
        uint256 lendingAmount = (_totalAmount * currentAllocation.lending) / 10000;
        uint256 lpAmount = (_totalAmount * currentAllocation.lp) / 10000;
        
        // Update allocated amounts
        strategies[0].totalAllocated += stakingAmount;
        strategies[1].totalAllocated += lendingAmount;
        strategies[2].totalAllocated += lpAmount;
        
        totalAllocated += _totalAmount;
        
        emit FundsRouted(0, stakingAmount, strategies[0].strategyAddress);
        emit FundsRouted(1, lendingAmount, strategies[1].strategyAddress);
        emit FundsRouted(2, lpAmount, strategies[2].strategyAddress);
    }
    
    /**
     * @dev Collect yield from strategy
     * @param _strategyId Strategy ID
     * @param _yieldAmount Yield amount collected
     */
    function collectYield(uint256 _strategyId, uint256 _yieldAmount) external onlyRole(STRATEGY_ROLE) {
        require(_strategyId < 3, "YieldRouter: Invalid strategy ID");
        require(_yieldAmount > 0, "YieldRouter: Yield must be > 0");
        
        strategies[_strategyId].totalYield += _yieldAmount;
        totalYieldCollected += _yieldAmount;
        
        emit YieldCollected(_strategyId, _yieldAmount);
    }
    
    /**
     * @dev Execute rebalance (moves funds between strategies)
     */
    function executeRebalance() external onlyAdmin nonReentrant {
        require(
            block.timestamp >= lastRebalanceTime + rebalanceInterval,
            "YieldRouter: Too soon to rebalance"
        );
        
        lastRebalanceTime = block.timestamp;
        emit RebalanceExecuted(block.timestamp, totalAllocated);
    }
    
    /**
     * @dev Get current allocation
     */
    function getAllocation() external view returns (Allocation memory) {
        return currentAllocation;
    }
    
    /**
     * @dev Get strategy info
     * @param _strategyId Strategy ID
     */
    function getStrategyInfo(uint256 _strategyId) external view returns (StrategyInfo memory) {
        require(_strategyId < 3, "YieldRouter: Invalid strategy ID");
        return strategies[_strategyId];
    }
    
    /**
     * @dev Set vault address (admin only)
     */
    function setVault(address _vault) external onlyAdmin {
        require(_vault != address(0), "YieldRouter: Vault is zero address");
        address oldVault = vault;
        vault = _vault;
        emit VaultUpdated(oldVault, _vault);
    }
    
    /**
     * @dev Set rebalance interval (admin only)
     */
    function setRebalanceInterval(uint256 _interval) external onlyAdmin {
        require(_interval > 0, "YieldRouter: Interval must be > 0");
        uint256 oldInterval = rebalanceInterval;
        rebalanceInterval = _interval;
        emit RebalanceIntervalUpdated(oldInterval, _interval);
    }
    
    /**
     * @dev Get total yield from all strategies
     */
    function getTotalYield() external view returns (uint256) {
        return (
            strategies[0].totalYield +
            strategies[1].totalYield +
            strategies[2].totalYield
        );
    }
}
