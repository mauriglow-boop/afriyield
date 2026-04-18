// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts/proxy/utils/UUPSUpgradeable.sol";

/**
 * @title Vault
 * @dev Share-based vault for storing deposits and auto-compounding yield
 * Users deposit ETH and receive vault shares. Yield accrues automatically.
 */
contract Vault is ERC20, AccessControl, ReentrancyGuard, Pausable, UUPSUpgradeable, Initializable {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant STRATEGY_ROLE = keccak256("STRATEGY_ROLE");
    bytes32 public constant ROUTER_ROLE = keccak256("ROUTER_ROLE");
    
    uint256 public constant FEE_DENOMINATOR = 10000;
    uint256 public performanceFee = 100; // 1% default
    uint256 public withdrawalFee = 50;   // 0.5% default
    
    address public treasury;
    address public yieldRouter;
    
    /**
     * @notice Total amount deposited (not including yield)
     */
    uint256 public totalDeposits;
    
    /**
     * @notice Total yield accrued
     */
    uint256 public totalYield;
    
    /**
     * @notice Total fees collected
     */
    uint256 public totalFeesCollected;
    
    /**
     * @notice Price per share (with 18 decimals precision)
     */
    uint256 public pricePerShare = 1e18;
    
    mapping(address => uint256) public userDeposits;
    mapping(address => uint256) public lastDepositTime;
    
    event Deposit(address indexed user, uint256 amount, uint256 shares, uint256 timestamp);
    event Withdraw(address indexed user, uint256 amount, uint256 shares, uint256 timestamp);
    event YieldAccrued(uint256 amount, uint256 newPricePerShare);
    event FeeCollected(uint256 amount, string feeType);
    event PricePerShareUpdated(uint256 oldPrice, uint256 newPrice);
    event PerformanceFeeUpdated(uint256 oldFee, uint256 newFee);
    event WithdrawalFeeUpdated(uint256 oldFee, uint256 newFee);
    event TreasuryUpdated(address oldTreasury, address newTreasury);
    event YieldRouterUpdated(address oldRouter, address newRouter);
    
    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "Vault: Not admin");
        _;
    }
    
    modifier onlyStrategy() {
        require(hasRole(STRATEGY_ROLE, msg.sender), "Vault: Not strategy");
        _;
    }
    
    constructor() ERC20("AfriYield Vault", "ayVAULT") {
        _disableInitializers();
    }
    
    function initialize(address _treasury) external initializer {
        require(_treasury != address(0), "Vault: Treasury is zero address");
        
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        treasury = _treasury;
        
        totalDeposits = 0;
        totalYield = 0;
        totalFeesCollected = 0;
    }
    
    function _authorizeUpgrade(address newImplementation) internal override onlyRole(ADMIN_ROLE) {}
    
    /**
     * @dev Deposit ETH and receive vault shares
     * @notice Emits Deposit event with amount and shares minted
     */
    function deposit() external payable nonReentrant whenNotPaused {
        require(msg.value > 0, "Vault: Deposit must be > 0");
        require(msg.sender != address(0), "Vault: Sender is zero address");
        
        uint256 shares = _calculateShares(msg.value);
        require(shares > 0, "Vault: Shares calculated as zero");
        
        userDeposits[msg.sender] += msg.value;
        lastDepositTime[msg.sender] = block.timestamp;
        totalDeposits += msg.value;
        
        _mint(msg.sender, shares);
        
        emit Deposit(msg.sender, msg.value, shares, block.timestamp);
    }
    
    /**
     * @dev Withdraw by burning shares
     * @param _shares Number of shares to burn
     * @notice Charges withdrawal fee
     */
    function withdraw(uint256 _shares) external nonReentrant {
        require(_shares > 0, "Vault: Shares must be > 0");
        require(balanceOf(msg.sender) >= _shares, "Vault: Insufficient shares");
        
        uint256 amount = _calculateAmount(_shares);
        require(amount > 0, "Vault: Calculated amount is zero");
        require(address(this).balance >= amount, "Vault: Insufficient balance");
        
        // Calculate withdrawal fee
        uint256 fee = (amount * withdrawalFee) / FEE_DENOMINATOR;
        uint256 netAmount = amount - fee;
        
        // Burn shares and update state
        _burn(msg.sender, _shares);
        userDeposits[msg.sender] = userDeposits[msg.sender] > amount ? 
            userDeposits[msg.sender] - amount : 0;
        totalDeposits = totalDeposits > amount ? totalDeposits - amount : 0;
        totalFeesCollected += fee;
        
        // Send fee to treasury
        if (fee > 0) {
            (bool feeSuccess, ) = payable(treasury).call{value: fee}("");
            require(feeSuccess, "Vault: Fee transfer failed");
            emit FeeCollected(fee, "withdrawal");
        }
        
        // Send net amount to user
        (bool success, ) = payable(msg.sender).call{value: netAmount}("");
        require(success, "Vault: Withdrawal failed");
        
        emit Withdraw(msg.sender, netAmount, _shares, block.timestamp);
    }
    
    /**
     * @dev Called by strategy to add yield (auto-compounds)
     * @param _amount Yield amount in ETH
     * @notice Updates pricePerShare to reflect yield
     */
    function accrueYield(uint256 _amount) external onlyStrategy nonReentrant {
        require(_amount > 0, "Vault: Yield must be > 0");
        
        totalYield += _amount;
        
        // Calculate and collect performance fee
        uint256 fee = (_amount * performanceFee) / FEE_DENOMINATOR;
        uint256 netYield = _amount - fee;
        
        totalFeesCollected += fee;
        
        // Update price per share (increases due to yield)
        uint256 oldPrice = pricePerShare;
        if (totalSupply() > 0) {
            uint256 assets = address(this).balance;
            pricePerShare = (assets * 1e18) / totalSupply();
        }
        
        // Send fee to treasury
        if (fee > 0) {
            (bool success, ) = payable(treasury).call{value: fee}("");
            require(success, "Vault: Fee transfer failed");
            emit FeeCollected(fee, "performance");
        }
        
        emit YieldAccrued(netYield, pricePerShare);
        emit PricePerShareUpdated(oldPrice, pricePerShare);
    }
    
    /**
     * @dev Calculate shares from deposit amount based on current price per share
     * @param _amount Deposit amount in ETH
     * @return shares Number of shares to mint
     */
    function _calculateShares(uint256 _amount) internal view returns (uint256) {
        if (totalSupply() == 0) {
            return _amount; // First deposit: 1 ETH = 1 share
        }
        return (_amount * 1e18) / pricePerShare;
    }
    
    /**
     * @dev Calculate amount from shares based on current price per share
     * @param _shares Number of shares to burn
     * @return amount Amount in ETH
     */
    function _calculateAmount(uint256 _shares) internal view returns (uint256) {
        if (totalSupply() == 0) {
            return 0;
        }
        return (_shares * pricePerShare) / 1e18;
    }
    
    /**
     * @dev Get total assets (deposits + yield)
     */
    function totalAssets() external view returns (uint256) {
        return address(this).balance;
    }
    
    /**
     * @dev Get user's share in ETH equivalent
     */
    function getShareValue(address _user) external view returns (uint256) {
        return _calculateAmount(balanceOf(_user));
    }
    
    /**
     * @dev Set performance fee (admin only)
     */
    function setPerformanceFee(uint256 _fee) external onlyAdmin {
        require(_fee <= 500, "Vault: Fee too high (max 5%)");
        uint256 oldFee = performanceFee;
        performanceFee = _fee;
        emit PerformanceFeeUpdated(oldFee, _fee);
    }
    
    /**
     * @dev Set withdrawal fee (admin only)
     */
    function setWithdrawalFee(uint256 _fee) external onlyAdmin {
        require(_fee <= 500, "Vault: Fee too high (max 5%)");
        uint256 oldFee = withdrawalFee;
        withdrawalFee = _fee;
        emit WithdrawalFeeUpdated(oldFee, _fee);
    }
    
    /**
     * @dev Set treasury address (admin only)
     */
    function setTreasury(address _treasury) external onlyAdmin {
        require(_treasury != address(0), "Vault: Treasury is zero address");
        address oldTreasury = treasury;
        treasury = _treasury;
        emit TreasuryUpdated(oldTreasury, _treasury);
    }
    
    /**
     * @dev Set yield router (admin only)
     */
    function setYieldRouter(address _router) external onlyAdmin {
        require(_router != address(0), "Vault: Router is zero address");
        address oldRouter = yieldRouter;
        yieldRouter = _router;
        emit YieldRouterUpdated(oldRouter, _router);
    }
    
    /**
     * @dev Grant strategy role (admin only)
     */
    function grantStrategyRole(address _strategy) external onlyAdmin {
        require(_strategy != address(0), "Vault: Strategy is zero address");
        grantRole(STRATEGY_ROLE, _strategy);
    }
    
    /**
     * @dev Pause vault (admin only)
     */
    function pause() external onlyAdmin {
        _pause();
    }
    
    /**
     * @dev Unpause vault (admin only)
     */
    function unpause() external onlyAdmin {
        _unpause();
    }
    
    /**
     * @dev Allow receiving ETH
     */
    receive() external payable {}
}
