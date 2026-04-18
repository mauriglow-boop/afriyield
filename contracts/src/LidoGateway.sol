// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

interface IStETH is IERC20 {
    function submit(address _referral) external payable returns (uint256);
    function getPooledEthByShares(uint256 _sharesAmount) external view returns (uint256);
    function getSharesByPooledEth(uint256 _pooledEthAmount) external view returns (uint256);
}

interface IWithdrawalQueue {
    function requestWithdrawals(uint256[] calldata amounts, address recipient)
        external
        returns (uint256[] memory requestIds);
    function claimWithdrawal(uint256 _requestId) external;
}

/**
 * @title LidoGateway
 * @dev Gateway to interact with Lido for ETH staking and unstaking
 * Handles stETH wrapping/unwrapping for AfriYield vault
 */
contract LidoGateway is AccessControl, ReentrancyGuard {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant STRATEGY_ROLE = keccak256("STRATEGY_ROLE");
    
    IStETH public stETH;
    IWithdrawalQueue public withdrawalQueue;
    address public vault;
    address public strategy;
    
    uint256 public totalStaked;
    uint256 public totalRewards;
    
    mapping(address => uint256) public userStakes;
    mapping(uint256 => bool) public pendingWithdrawals;
    
    event ETHStaked(uint256 indexed amount, uint256 stETHReceived, uint256 timestamp);
    event ETHUnstaked(uint256 indexed stETHAmount, uint256 ethReceived, uint256 timestamp);
    event RewardsCollected(uint256 indexed amount, uint256 timestamp);
    event WithdrawalRequested(uint256[] requestIds, uint256 timestamp);
    event WithdrawalClaimed(uint256 indexed requestId, uint256 ethReceived, uint256 timestamp);
    event StrategyUpdated(address oldStrategy, address newStrategy);
    event StETHUpdated(address oldStETH, address newStETH);
    event WithdrawalQueueUpdated(address oldQueue, address newQueue);
    
    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "LidoGateway: Not admin");
        _;
    }
    
    modifier onlyStrategy() {
        require(hasRole(STRATEGY_ROLE, msg.sender), "LidoGateway: Not strategy");
        _;
    }
    
    constructor(
        address _stETH,
        address _withdrawalQueue,
        address _vault
    ) {
        require(_stETH != address(0), "LidoGateway: stETH is zero address");
        require(_withdrawalQueue != address(0), "LidoGateway: WithdrawalQueue is zero address");
        require(_vault != address(0), "LidoGateway: Vault is zero address");
        
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        
        stETH = IStETH(_stETH);
        withdrawalQueue = IWithdrawalQueue(_withdrawalQueue);
        vault = _vault;
        
        totalStaked = 0;
        totalRewards = 0;
    }
    
    /**
     * @dev Stake ETH via Lido and receive stETH
     * @param _amount Amount of ETH to stake
     * @return stETHAmount Amount of stETH received
     */
    function stakeETH(uint256 _amount) external payable onlyStrategy nonReentrant returns (uint256) {
        require(msg.value == _amount, "LidoGateway: ETH amount mismatch");
        require(_amount > 0, "LidoGateway: Amount must be > 0");
        require(msg.sender == strategy, "LidoGateway: Only strategy can stake");
        
        // Submit ETH to Lido and receive stETH
        uint256 stETHAmount = stETH.submit{value: _amount}(address(0));
        require(stETHAmount > 0, "LidoGateway: stETH amount is zero");
        
        // Track stake
        userStakes[strategy] += stETHAmount;
        totalStaked += _amount;
        
        emit ETHStaked(_amount, stETHAmount, block.timestamp);
        
        return stETHAmount;
    }
    
    /**
     * @dev Request withdrawal of stETH (becomes pending)
     * @param _stETHAmounts Array of stETH amounts to withdraw
     * @return requestIds Array of withdrawal request IDs
     */
    function requestUnstakeETH(uint256[] calldata _stETHAmounts)
        external
        onlyStrategy
        nonReentrant
        returns (uint256[] memory)
    {
        require(_stETHAmounts.length > 0, "LidoGateway: Empty amounts array");
        require(msg.sender == strategy, "LidoGateway: Only strategy can request");
        
        // Approve withdrawal queue to spend stETH
        uint256 totalAmount = 0;
        for (uint256 i = 0; i < _stETHAmounts.length; i++) {
            require(_stETHAmounts[i] > 0, "LidoGateway: Amount must be > 0");
            totalAmount += _stETHAmounts[i];
        }
        
        stETH.approve(address(withdrawalQueue), totalAmount);
        
        // Request withdrawals
        uint256[] memory requestIds = withdrawalQueue.requestWithdrawals(
            _stETHAmounts,
            address(this)
        );
        
        // Mark as pending
        for (uint256 i = 0; i < requestIds.length; i++) {
            pendingWithdrawals[requestIds[i]] = true;
        }
        
        emit WithdrawalRequested(requestIds, block.timestamp);
        
        return requestIds;
    }
    
    /**
     * @dev Claim ETH from finalized withdrawal
     * @param _requestId Withdrawal request ID
     * @return ethReceived Amount of ETH received
     */
    function claimUnstakedETH(uint256 _requestId)
        external
        onlyStrategy
        nonReentrant
        returns (uint256)
    {
        require(pendingWithdrawals[_requestId], "LidoGateway: Request not pending");
        require(msg.sender == strategy, "LidoGateway: Only strategy can claim");
        
        uint256 balanceBefore = address(this).balance;
        
        // Claim from withdrawal queue
        withdrawalQueue.claimWithdrawal(_requestId);
        
        uint256 ethReceived = address(this).balance - balanceBefore;
        require(ethReceived > 0, "LidoGateway: No ETH received");
        
        // Mark as claimed
        pendingWithdrawals[_requestId] = false;
        
        // Transfer to vault/strategy
        (bool success, ) = payable(strategy).call{value: ethReceived}("");
        require(success, "LidoGateway: ETH transfer failed");
        
        emit WithdrawalClaimed(_requestId, ethReceived, block.timestamp);
        
        return ethReceived;
    }
    
    /**
     * @dev Collect staking rewards from stETH balance increase
     * @return rewards Amount of rewards collected
     */
    function collectRewards() external onlyStrategy nonReentrant returns (uint256) {
        require(msg.sender == strategy, "LidoGateway: Only strategy can collect");
        
        uint256 currentStETHBalance = stETH.balanceOf(address(this));
        uint256 currentETHEquivalent = stETH.getPooledEthByShares(currentStETHBalance);
        
        require(currentETHEquivalent > totalStaked, "LidoGateway: No rewards available");
        
        uint256 rewards = currentETHEquivalent - totalStaked;
        totalRewards += rewards;
        
        emit RewardsCollected(rewards, block.timestamp);
        
        return rewards;
    }
    
    /**
     * @dev Get stETH balance
     */
    function getStETHBalance() external view returns (uint256) {
        return stETH.balanceOf(address(this));
    }
    
    /**
     * @dev Get ETH equivalent of stETH balance (includes rewards)
     */
    function getETHEquivalent() external view returns (uint256) {
        uint256 stETHBalance = stETH.balanceOf(address(this));
        return stETH.getPooledEthByShares(stETHBalance);
    }
    
    /**
     * @dev Get estimated rewards
     */
    function getEstimatedRewards() external view returns (uint256) {
        uint256 stETHBalance = stETH.balanceOf(address(this));
        uint256 currentETHEquivalent = stETH.getPooledEthByShares(stETHBalance);
        
        if (currentETHEquivalent > totalStaked) {
            return currentETHEquivalent - totalStaked;
        }
        return 0;
    }
    
    /**
     * @dev Set strategy address (admin only)
     */
    function setStrategy(address _strategy) external onlyAdmin {
        require(_strategy != address(0), "LidoGateway: Strategy is zero address");
        address oldStrategy = strategy;
        strategy = _strategy;
        grantRole(STRATEGY_ROLE, _strategy);
        emit StrategyUpdated(oldStrategy, _strategy);
    }
    
    /**
     * @dev Set stETH address (admin only)
     */
    function setStETH(address _stETH) external onlyAdmin {
        require(_stETH != address(0), "LidoGateway: stETH is zero address");
        address oldStETH = address(stETH);
        stETH = IStETH(_stETH);
        emit StETHUpdated(oldStETH, _stETH);
    }
    
    /**
     * @dev Set withdrawal queue address (admin only)
     */
    function setWithdrawalQueue(address _queue) external onlyAdmin {
        require(_queue != address(0), "LidoGateway: Queue is zero address");
        address oldQueue = address(withdrawalQueue);
        withdrawalQueue = IWithdrawalQueue(_queue);
        emit WithdrawalQueueUpdated(oldQueue, _queue);
    }
    
    /**
     * @dev Allow receiving ETH
     */
    receive() external payable {}
}
