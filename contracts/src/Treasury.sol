// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title Treasury
 * @dev Manages fee collection and distribution for AfriYield
 */
contract Treasury is AccessControl, ReentrancyGuard {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant COLLECTOR_ROLE = keccak256("COLLECTOR_ROLE");
    bytes32 public constant BENEFICIARY_ROLE = keccak256("BENEFICIARY_ROLE");
    
    uint256 public totalFeesCollected;
    uint256 public totalDistributed;
    
    struct BeneficiaryAllocation {
        address beneficiary;
        uint256 percentage; // basis points (0-10000)
        uint256 totalReceived;
    }
    
    mapping(address => BeneficiaryAllocation) public beneficiaries;
    address[] public beneficiaryList;
    
    event FeesCollected(uint256 indexed amount, string feeType);
    event FundsDistributed(address indexed beneficiary, uint256 amount);
    event BeneficiaryAdded(address indexed beneficiary, uint256 percentage);
    event BeneficiaryRemoved(address indexed beneficiary);
    event BeneficiaryPercentageUpdated(address indexed beneficiary, uint256 oldPercentage, uint256 newPercentage);
    
    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "Treasury: Not admin");
        _;
    }
    
    modifier onlyCollector() {
        require(hasRole(COLLECTOR_ROLE, msg.sender), "Treasury: Not collector");
        _;
    }
    
    constructor() {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(COLLECTOR_ROLE, msg.sender);
        
        totalFeesCollected = 0;
        totalDistributed = 0;
    }
    
    /**
     * @dev Receive fees
     */
    function collectFees(string calldata _feeType) external payable onlyCollector {
        require(msg.value > 0, "Treasury: Amount must be > 0");
        totalFeesCollected += msg.value;
        emit FeesCollected(msg.value, _feeType);
    }
    
    /**
     * @dev Add beneficiary
     */
    function addBeneficiary(address _beneficiary, uint256 _percentage) external onlyAdmin {
        require(_beneficiary != address(0), "Treasury: Beneficiary is zero address");
        require(_percentage > 0 && _percentage <= 10000, "Treasury: Invalid percentage");
        require(beneficiaries[_beneficiary].beneficiary == address(0), "Treasury: Already beneficiary");
        
        beneficiaries[_beneficiary] = BeneficiaryAllocation({
            beneficiary: _beneficiary,
            percentage: _percentage,
            totalReceived: 0
        });
        beneficiaryList.push(_beneficiary);
        
        emit BeneficiaryAdded(_beneficiary, _percentage);
    }
    
    /**
     * @dev Remove beneficiary
     */
    function removeBeneficiary(address _beneficiary) external onlyAdmin {
        require(beneficiaries[_beneficiary].beneficiary != address(0), "Treasury: Not beneficiary");
        
        delete beneficiaries[_beneficiary];
        
        for (uint256 i = 0; i < beneficiaryList.length; i++) {
            if (beneficiaryList[i] == _beneficiary) {
                beneficiaryList[i] = beneficiaryList[beneficiaryList.length - 1];
                beneficiaryList.pop();
                break;
            }
        }
        
        emit BeneficiaryRemoved(_beneficiary);
    }
    
    /**
     * @dev Update beneficiary percentage
     */
    function updateBeneficiaryPercentage(address _beneficiary, uint256 _newPercentage) external onlyAdmin {
        require(beneficiaries[_beneficiary].beneficiary != address(0), "Treasury: Not beneficiary");
        require(_newPercentage > 0 && _newPercentage <= 10000, "Treasury: Invalid percentage");
        
        uint256 oldPercentage = beneficiaries[_beneficiary].percentage;
        beneficiaries[_beneficiary].percentage = _newPercentage;
        
        emit BeneficiaryPercentageUpdated(_beneficiary, oldPercentage, _newPercentage);
    }
    
    /**
     * @dev Distribute funds to beneficiaries
     */
    function distributeFunds() external onlyAdmin nonReentrant {
        require(address(this).balance > 0, "Treasury: No funds to distribute");
        require(beneficiaryList.length > 0, "Treasury: No beneficiaries");
        
        uint256 availableBalance = address(this).balance;
        
        for (uint256 i = 0; i < beneficiaryList.length; i++) {
            address beneficiary = beneficiaryList[i];
            uint256 percentage = beneficiaries[beneficiary].percentage;
            uint256 amount = (availableBalance * percentage) / 10000;
            
            if (amount > 0) {
                beneficiaries[beneficiary].totalReceived += amount;
                totalDistributed += amount;
                
                (bool success, ) = payable(beneficiary).call{value: amount}("");
                require(success, "Treasury: Distribution failed");
                
                emit FundsDistributed(beneficiary, amount);
            }
        }
    }
    
    /**
     * @dev Get beneficiary count
     */
    function getBeneficiaryCount() external view returns (uint256) {
        return beneficiaryList.length;
    }
    
    /**
     * @dev Get beneficiary at index
     */
    function getBeneficiaryAt(uint256 _index) external view returns (address) {
        require(_index < beneficiaryList.length, "Treasury: Index out of bounds");
        return beneficiaryList[_index];
    }
    
    /**
     * @dev Get treasury balance
     */
    function getTreasuryBalance() external view returns (uint256) {
        return address(this).balance;
    }
    
    /**
     * @dev Allow receiving ETH
     */
    receive() external payable {
        emit FeesCollected(msg.value, "direct_transfer");
        totalFeesCollected += msg.value;
    }
}
