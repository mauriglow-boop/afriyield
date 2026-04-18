// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "lib/openzeppelin-contracts/contracts/access/AccessControl.sol";
import "lib/openzeppelin-contracts/contracts/utils/ReentrancyGuard.sol";
import "lib/openzeppelin-contracts/contracts/proxy/utils/UUPSUpgradeable.sol";
import "lib/openzeppelin-contracts/contracts/proxy/utils/Initializable.sol";

interface IWrappedToken {
    function mint(address to, uint256 amount) external;
    function burn(address from, uint256 amount) external;
}

/**
 * @title Bridge
 * @dev Simple cross-chain bridge for locking native ETH and minting wrapped chain token
 */
contract Bridge is AccessControl, ReentrancyGuard, UUPSUpgradeable, Initializable {
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");

    IWrappedToken public wrappedToken;
    mapping(address => uint256) public lockedNative;
    bool public paused;

    event NativeDeposited(address indexed sender, uint256 amount);
    event NativeRedeemed(address indexed sender, uint256 amount);
    event Paused(bool pausedState);
    event WrappedTokenUpdated(address indexed newToken);

    modifier onlyAdmin() {
        require(hasRole(ADMIN_ROLE, msg.sender), "Bridge: Not admin");
        _;
    }

    modifier notPaused() {
        require(!paused, "Bridge: paused");
        _;
    }

    constructor(IWrappedToken _wrappedToken) {
        require(address(_wrappedToken) != address(0), "Bridge: wrapped token zero");
        
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);

        wrappedToken = _wrappedToken;
        paused = false;
    }

    function initialize(IWrappedToken _wrappedToken) external initializer {
        require(address(_wrappedToken) != address(0), "Bridge: wrapped token zero");

        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);

        wrappedToken = _wrappedToken;
        paused = false;
    }

    function _authorizeUpgrade(address newImplementation) internal override onlyRole(ADMIN_ROLE) {}

    function setWrappedToken(IWrappedToken _wrappedToken) external onlyAdmin {
        require(address(_wrappedToken) != address(0), "Bridge: wrapped token zero");
        wrappedToken = _wrappedToken;
        emit WrappedTokenUpdated(address(_wrappedToken));
    }

    function pause() external onlyAdmin {
        paused = true;
        emit Paused(true);
    }

    function unpause() external onlyAdmin {
        paused = false;
        emit Paused(false);
    }

    function depositETH(address recipient) external payable nonReentrant notPaused {
        require(msg.value > 0, "Bridge: deposit amount must be > 0");
        require(recipient != address(0), "Bridge: recipient zero address");

        lockedNative[recipient] += msg.value;

        // mint wrapped to recipient (1:1 for design demo)
        wrappedToken.mint(recipient, msg.value);

        emit NativeDeposited(recipient, msg.value);
    }

    function redeemNative(uint256 amount) external nonReentrant notPaused {
        require(amount > 0, "Bridge: amount must be > 0");
        require(lockedNative[msg.sender] >= amount, "Bridge: insufficient locked native");

        lockedNative[msg.sender] -= amount;

        // burn wrapped token 1:1 in this prototype
        wrappedToken.burn(msg.sender, amount);

        (bool sent, ) = msg.sender.call{value: amount}("");
        require(sent, "Bridge: native transfer failed");

        emit NativeRedeemed(msg.sender, amount);
    }

    receive() external payable {
        revert("Bridge: send via depositETH");
    }
}
