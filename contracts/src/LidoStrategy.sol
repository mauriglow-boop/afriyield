// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

interface IVault {
    function accrueYield(uint256 amount) external;
}

interface ILidoGateway {
    function stakeETH(uint256 amount) external payable returns (uint256);
    function collectRewards() external returns (uint256);
    function getETHEquivalent() external view returns (uint256);
    function getStETHBalance() external view returns (uint256);
}

/**
 * @title LidoStrategy
 * @dev Strategy for staking ETH via Lido and harvesting staking rewards
 */
contract LidoStrategy is AccessControl, ReentrancyGuard {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant ROUTER_ROLE = keccak256("ROUTER_ROLE");
    
    IVault public vault;
    ILidoGateway public lidoGateway;
    
    uint256 public totalDeposited;
    uint256 public totalRewards;
    uint256 public lastHarvestTime;
    uint256 public harvestInterval = 1 days;
    
    event Deposited(uint256 indexed amount, uint256 stETHReceived, uint256 timestamp);
    event RewardsHarvested(uint256 indexed amount, uint256 timestamp);
    event HarvestIntervalUpdated(uint256 oldInterval, uint256 newInterval);
    event LidoGatewayUpdated(address oldGateway, address newGateway);
    
    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "LidoStrategy: Not admin");
        _;
    }
    
    modifier onlyRouter() {
        require(hasRole(ROUTER_ROLE, msg.sender), "LidoStrategy: Not router");
        _;
    }
    
    constructor(address _vault, address _lidoGateway) {
        require(_vault != address(0), "LidoStrategy: Vault is zero address");
        require(_lidoGateway != address(0), "LidoStrategy: LidoGateway is zero address");
        
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        
        vault = IVault(_vault);
        lidoGateway = ILidoGateway(_lidoGateway);
        
        totalDeposited = 0;
        totalRewards = 0;
        lastHarvestTime = block.timestamp;
    }
    
    /**
     * @dev Deposit ETH into Lido staking
     * @param _amount Amount of ETH to deposit
     */
    function deposit(uint256 _amount) external payable onlyRouter nonReentrant {
        require(msg.value == _amount, "LidoStrategy: ETH amount mismatch");
        require(_amount > 0, "LidoStrategy: Amount must be > 0");
        
        uint256 stETHReceived = lidoGateway.stakeETH{value: _amount}(_amount);
        require(stETHReceived > 0, "LidoStrategy: No stETH received");
        
        totalDeposited += _amount;
        
        emit Deposited(_amount, stETHReceived, block.timestamp);
    }
    
    /**
     * @dev Harvest staking rewards and accrue to vault
     */
    function harvestRewards() external onlyAdmin nonReentrant {
        require(
            block.timestamp >= lastHarvestTime + harvestInterval,
            "LidoStrategy: Too soon to harvest"
        );
        
        uint256 rewards = lidoGateway.collectRewards();
        require(rewards > 0, "LidoStrategy: No rewards to harvest");
        
        totalRewards += rewards;
        lastHarvestTime = block.timestamp;
        
        // Accrue yield to vault
        vault.accrueYield(rewards);
        
        emit RewardsHarvested(rewards, block.timestamp);
    }
    
    /**
     * @dev Get total ETH equivalent (deposits + rewards)
     */
    function getTotalAssets() external view returns (uint256) {
        return lidoGateway.getETHEquivalent();
    }
    
    /**
     * @dev Get stETH balance
     */
    function getStETHBalance() external view returns (uint256) {
        return lidoGateway.getStETHBalance();
    }
    
    /**
     * @dev Set harvest interval (admin only)
     */
    function setHarvestInterval(uint256 _interval) external onlyAdmin {
        require(_interval > 0, "LidoStrategy: Interval must be > 0");
        uint256 oldInterval = harvestInterval;
        harvestInterval = _interval;
        emit HarvestIntervalUpdated(oldInterval, _interval);
    }
    
    /**
     * @dev Set Lido gateway (admin only)
     */
    function setLidoGateway(address _gateway) external onlyAdmin {
        require(_gateway != address(0), "LidoStrategy: Gateway is zero address");
        address oldGateway = address(lidoGateway);
        lidoGateway = ILidoGateway(_gateway);
        emit LidoGatewayUpdated(oldGateway, _gateway);
    }
    
    /**
     * @dev Grant router role
     */
    function grantRouterRole(address _router) external onlyAdmin {
        require(_router != address(0), "LidoStrategy: Router is zero address");
        grantRole(ROUTER_ROLE, _router);
    }
    
    /**
     * @dev Allow receiving ETH from Lido
     */
    receive() external payable {}
}
