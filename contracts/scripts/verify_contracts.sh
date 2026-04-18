#!/bin/bash

# AfriYield Contract Verification Script
# Run this after successful deployment to verify contracts on Etherscan

set -e

# Load environment variables
if [ -f ".env.prod" ]; then
    source .env.prod
else
    echo "❌ .env.prod file not found. Please create it with your production environment variables."
    exit 1
fi

# Check required environment variables
if [ -z "$ETHERSCAN_API_KEY" ]; then
    echo "❌ ETHERSCAN_API_KEY not set in .env.prod"
    exit 1
fi

# Contract addresses (update these after deployment)
VAULT_ADDRESS="${VAULT_CONTRACT_ADDRESS:-0x0000000000000000000000000000000000000000}"
LIDO_GATEWAY_ADDRESS="${LIDO_GATEWAY_CONTRACT_ADDRESS:-0x0000000000000000000000000000000000000000}"
YIELD_ROUTER_ADDRESS="${YIELD_ROUTER_CONTRACT_ADDRESS:-0x0000000000000000000000000000000000000000}"
TREASURY_ADDRESS="${TREASURY_CONTRACT_ADDRESS:-0x0000000000000000000000000000000000000000}"
GOVERNANCE_ADDRESS="${GOVERNANCE_CONTRACT_ADDRESS:-0x0000000000000000000000000000000000000000}"
AYC_TOKEN_ADDRESS="${AYC_TOKEN_CONTRACT_ADDRESS:-0x0000000000000000000000000000000000000000}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🔍 Verifying AfriYield contracts on Etherscan...${NC}"
echo ""

# Function to verify contract
verify_contract() {
    local contract_name="$1"
    local contract_address="$2"
    local contract_file="$3"
    local constructor_args="$4"

    echo -e "${YELLOW}Verifying ${contract_name}...${NC}"

    if [ "$contract_address" = "0x0000000000000000000000000000000000000000" ]; then
        echo -e "${RED}❌ ${contract_name} address not set${NC}"
        return 1
    fi

    # Run forge verify-contract
    if forge verify-contract \
        --chain mainnet \
        --etherscan-api-key "$ETHERSCAN_API_KEY" \
        "$contract_address" \
        "$contract_file" \
        $constructor_args; then

        echo -e "${GREEN}✅ ${contract_name} verified successfully${NC}"
        return 0
    else
        echo -e "${RED}❌ ${contract_name} verification failed${NC}"
        return 1
    fi
}

# Verify each contract
failed_verifications=0

# 1. Verify AfriYield Token
if ! verify_contract "AfriYield Token" "$AYC_TOKEN_ADDRESS" "src/AfriYieldToken.sol:AfriYieldToken"; then
    ((failed_verifications++))
fi

# 2. Verify Treasury
if ! verify_contract "Treasury" "$TREASURY_ADDRESS" "src/Treasury.sol:Treasury"; then
    ((failed_verifications++))
fi

# 3. Verify Vault
if ! verify_contract "Vault" "$VAULT_ADDRESS" "src/Vault.sol:Vault" "--constructor-args $(cast abi-encode \"constructor(address,address)\" $AYC_TOKEN_ADDRESS $TREASURY_ADDRESS)"; then
    ((failed_verifications++))
fi

# 4. Verify Lido Gateway
if ! verify_contract "Lido Gateway" "$LIDO_GATEWAY_ADDRESS" "src/LidoGateway.sol:LidoGateway" "--constructor-args $(cast abi-encode \"constructor(address,address,address,address)\" $VAULT_ADDRESS 0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84 0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2 0xE592427A0AEce92De3Edee1F18E0157C05861564)"; then
    ((failed_verifications++))
fi

# 5. Verify Yield Router
if ! verify_contract "Yield Router" "$YIELD_ROUTER_ADDRESS" "src/YieldRouter.sol:YieldRouter" "--constructor-args $(cast abi-encode \"constructor(address)\" $VAULT_ADDRESS)"; then
    ((failed_verifications++))
fi

# 6. Verify Governance
if ! verify_contract "Governance" "$GOVERNANCE_ADDRESS" "src/Governance.sol:Governance" "--constructor-args $(cast abi-encode \"constructor(address)\" $AYC_TOKEN_ADDRESS)"; then
    ((failed_verifications++))
fi

echo ""
echo -e "${BLUE}=== VERIFICATION SUMMARY ===${NC}"

if [ $failed_verifications -eq 0 ]; then
    echo -e "${GREEN}🎉 All contracts verified successfully!${NC}"
    echo ""
    echo -e "${GREEN}Contract addresses are now publicly verifiable on Etherscan.${NC}"
    echo -e "${GREEN}This increases transparency and trust for users.${NC}"
    exit 0
else
    echo -e "${RED}❌ $failed_verifications contract(s) failed verification${NC}"
    echo ""
    echo -e "${YELLOW}💡 Troubleshooting tips:${NC}"
    echo -e "${YELLOW}   - Check that contract addresses are correct${NC}"
    echo -e "${YELLOW}   - Ensure ETHERSCAN_API_KEY is valid${NC}"
    echo -e "${YELLOW}   - Verify constructor arguments match deployment${NC}"
    echo -e "${YELLOW}   - Check Etherscan API rate limits${NC}"
    exit 1
fi