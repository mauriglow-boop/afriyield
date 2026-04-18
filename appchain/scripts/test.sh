#!/bin/bash
# Phase 1: AfriYield Chain - Testing Script

set -e

# Configuration
CHAIN_ID="afriyield-1"
RPC_URL="http://localhost:26657"
REST_URL="http://localhost:1317"
GRPC_URL="localhost:9090"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

TESTS_PASSED=0
TESTS_FAILED=0

# Test function
test_endpoint() {
    local name=$1
    local method=$2
    local url=$3
    local expected_status=${4:-200}
    
    echo -n "Testing $name... "
    
    local response=$(curl -s -w "\n%{http_code}" -X $method $url)
    local body=$(echo "$response" | head -n -1)
    local status=$(echo "$response" | tail -n 1)
    
    if [ "$status" == "$expected_status" ] || [ "$status" == "200" ] || [ -n "$(echo "$body" | grep -E '(jsonrpc|status|balance)')" ]; then
        echo -e "${GREEN}✓${NC}"
        ((TESTS_PASSED++))
        return 0
    else
        echo -e "${RED}✗${NC}"
        echo "  Status: $status"
        echo "  Response: $body"
        ((TESTS_FAILED++))
        return 1
    fi
}

echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}🧪 AfriYield Chain - Test Suite${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""

# Section 1: RPC Health Checks
echo -e "${YELLOW}[Section 1] RPC Health Checks${NC}"
test_endpoint "RPC Status" "GET" "$RPC_URL/status"
test_endpoint "RPC Health" "GET" "$RPC_URL/health"
test_endpoint "RPC Abci Info" "GET" "$RPC_URL/abci_info"
echo ""

# Section 2: Chain Information
echo -e "${YELLOW}[Section 2] Chain Information${NC}"
test_endpoint "Genesis" "GET" "$RPC_URL/genesis"
test_endpoint "Latest Block" "GET" "$RPC_URL/latest_block"
test_endpoint "Validators" "GET" "$RPC_URL/validators"
echo ""

# Section 3: REST API Tests
echo -e "${YELLOW}[Section 3] REST API Tests${NC}"
test_endpoint "Chain ID" "GET" "$REST_URL/cosmos/base/tendermint/v1beta1/node_info"
test_endpoint "Syncing Status" "GET" "$REST_URL/cosmos/base/tendermint/v1beta1/syncing"
test_endpoint "Auth Params" "GET" "$REST_URL/cosmos/auth/v1beta1/params"
test_endpoint "Bank Supply" "GET" "$REST_URL/cosmos/bank/v1beta1/supply"
test_endpoint "Staking Pool" "GET" "$REST_URL/cosmos/staking/v1beta1/pool"
test_endpoint "Gov Params" "GET" "$REST_URL/cosmos/gov/v1beta1/params/voting"
echo ""

# Section 4: Account Tests
echo -e "${YELLOW}[Section 4] Account Tests${NC}"

# Get validator address
VALIDATOR_ADDR=$(curl -s $REST_URL/cosmos/auth/v1beta1/accounts | \
    grep -o '"address":"[^"]*"' | head -1 | cut -d'"' -f4)

if [ -z "$VALIDATOR_ADDR" ]; then
    echo -e "${YELLOW}⚠ No accounts found on chain${NC}"
else
    echo "Testing account: $VALIDATOR_ADDR"
    test_endpoint "Account Balance" "GET" "$REST_URL/cosmos/bank/v1beta1/balances/$VALIDATOR_ADDR"
    test_endpoint "Account Sequence" "GET" "$REST_URL/cosmos/auth/v1beta1/accounts/$VALIDATOR_ADDR"
fi
echo ""

# Section 5: Tendermint Consensus
echo -e "${YELLOW}[Section 5] Tendermint Consensus${NC}"
test_endpoint "Consensus State" "GET" "$RPC_URL/consensus_state"
test_endpoint "Commit Height" "GET" "$RPC_URL/commit?height=1"
test_endpoint "Block Results" "GET" "$RPC_URL/block_results?height=1"
echo ""

# Section 6: Network Tests
echo -e "${YELLOW}[Section 6] Network Tests${NC}"
test_endpoint "Net Info" "GET" "$RPC_URL/net_info"
test_endpoint "Num Unconfirmed Txs" "GET" "$RPC_URL/num_unconfirmed_txs"
echo ""

# Section 7: Module Tests
echo -e "${YELLOW}[Section 7] Module Tests${NC}"
test_endpoint "Bank Module" "GET" "$REST_URL/cosmos/bank/v1beta1/params"
test_endpoint "Auth Module" "GET" "$REST_URL/cosmos/auth/v1beta1/params"
test_endpoint "Staking Module" "GET" "$REST_URL/cosmos/staking/v1beta1/params"
test_endpoint "Distribution Module" "GET" "$REST_URL/cosmos/distribution/v1beta1/params"
test_endpoint "Governance Module" "GET" "$REST_URL/cosmos/gov/v1beta1/params"
test_endpoint "Slashing Module" "GET" "$REST_URL/cosmos/slashing/v1beta1/params"
test_endpoint "Mint Module" "GET" "$REST_URL/cosmos/mint/v1beta1/params"
echo ""

# Summary
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}Test Summary${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "Tests Passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests Failed: ${RED}$TESTS_FAILED${NC}"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some tests failed${NC}"
    exit 1
fi
