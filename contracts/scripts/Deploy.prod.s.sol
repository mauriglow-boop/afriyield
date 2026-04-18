// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "forge-std/Script.sol";
import "../src/Vault.sol";
import "../src/LidoGateway.sol";
import "../src/YieldRouter.sol";
import "../src/Treasury.sol";
import "../src/Governance.sol";
import "../src/AfriYieldToken.sol";

contract DeployProd is Script {
    // Contract addresses will be stored here after deployment
    Vault public vault;
    LidoGateway public lidoGateway;
    YieldRouter public yieldRouter;
    Treasury public treasury;
    Governance public governance;
    AfriYieldToken public aycToken;

    // Deployment parameters
    address public constant WETH = 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2;
    address public constant LIDO_STETH = 0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84;
    address public constant UNISWAP_V3_ROUTER = 0xE592427A0AEce92De3Edee1F18E0157C05861564;

    function run() external {
        uint256 deployerPrivateKey = vm.envUint("PRIVATE_KEY");

        // Start broadcasting transactions
        vm.startBroadcast(deployerPrivateKey);

        console.log("Starting AfriYield production deployment...");

        // 1. Deploy AfriYield Token
        console.log("Deploying AfriYield Token...");
        aycToken = new AfriYieldToken();
        console.log("AfriYield Token deployed at:", address(aycToken));

        // 2. Deploy Treasury
        console.log("Deploying Treasury...");
        treasury = new Treasury();
        console.log("Treasury deployed at:", address(treasury));

        // 3. Deploy Vault
        console.log("Deploying Vault...");
        vault = new Vault(address(aycToken), address(treasury));
        console.log("Vault deployed at:", address(vault));

        // 4. Deploy Lido Gateway
        console.log("Deploying Lido Gateway...");
        lidoGateway = new LidoGateway(
            address(vault),
            LIDO_STETH,
            WETH,
            UNISWAP_V3_ROUTER
        );
        console.log("Lido Gateway deployed at:", address(lidoGateway));

        // 5. Deploy Yield Router
        console.log("Deploying Yield Router...");
        yieldRouter = new YieldRouter(address(vault));
        console.log("Yield Router deployed at:", address(yieldRouter));

        // 6. Deploy Governance
        console.log("Deploying Governance...");
        governance = new Governance(address(aycToken));
        console.log("Governance deployed at:", address(governance));

        // 7. Initialize contracts
        console.log("Initializing contracts...");

        // Initialize Vault with Yield Router
        vault.initialize(address(yieldRouter), address(treasury));

        // Add Lido protocol to Yield Router (100% allocation initially)
        yieldRouter.addProtocol(address(lidoGateway), 10000); // 100% = 10000 basis points

        // Transfer ownership to Governance
        vault.transferOwnership(address(governance));
        treasury.transferOwnership(address(governance));
        yieldRouter.transferOwnership(address(governance));

        // Mint initial supply to treasury (if needed)
        // aycToken.mint(address(treasury), 1000000 * 10**18); // 1M AYC

        vm.stopBroadcast();

        console.log("");
        console.log("=== DEPLOYMENT COMPLETE ===");
        console.log("AfriYield Token:", address(aycToken));
        console.log("Vault:", address(vault));
        console.log("Lido Gateway:", address(lidoGateway));
        console.log("Yield Router:", address(yieldRouter));
        console.log("Treasury:", address(treasury));
        console.log("Governance:", address(governance));
        console.log("");
        console.log("Please update the backend .env.prod file with these addresses.");
        console.log("Then run the contract verification script.");
    }
}