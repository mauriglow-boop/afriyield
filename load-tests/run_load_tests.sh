#!/bin/bash

# AfriYield Load Testing Suite Runner
# This script runs comprehensive load tests for the entire platform

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOAD_TESTS_DIR="${PROJECT_ROOT}/load-tests"
RESULTS_DIR="${LOAD_TESTS_DIR}/results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

# Create results directory
mkdir -p "${RESULTS_DIR}"

# Environment variables
export BASE_URL="${BASE_URL:-http://localhost:8000}"
export FRONTEND_URL="${FRONTEND_URL:-http://localhost:3000}"
export RPC_URL="${RPC_URL:-https://mainnet.infura.io/v3/YOUR_INFURA_KEY}"

echo -e "${BLUE}🚀 Starting AfriYield Load Testing Suite${NC}"
echo -e "${BLUE}================================================${NC}"
echo "Timestamp: ${TIMESTAMP}"
echo "Results Directory: ${RESULTS_DIR}"
echo ""

# Function to run a k6 test
run_k6_test() {
    local test_name="$1"
    local test_file="$2"
    local output_file="${RESULTS_DIR}/${test_name}_${TIMESTAMP}.json"

    echo -e "${YELLOW}Running ${test_name}...${NC}"

    if k6 run --out json="${output_file}" "${test_file}"; then
        echo -e "${GREEN}✅ ${test_name} completed successfully${NC}"
        return 0
    else
        echo -e "${RED}❌ ${test_name} failed${NC}"
        return 1
    fi
}

# Function to check if services are running
check_services() {
    echo -e "${BLUE}Checking service availability...${NC}"

    # Check backend API
    if curl -s -f "${BASE_URL}/api/health/" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend API is running${NC}"
    else
        echo -e "${RED}❌ Backend API is not accessible at ${BASE_URL}${NC}"
        echo -e "${YELLOW}💡 Make sure the backend is running with: docker-compose up backend${NC}"
        return 1
    fi

    # Check frontend
    if curl -s -f "${FRONTEND_URL}" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Frontend is running${NC}"
    else
        echo -e "${RED}❌ Frontend is not accessible at ${FRONTEND_URL}${NC}"
        echo -e "${YELLOW}💡 Make sure the frontend is running with: cd frontend && npm start${NC}"
        return 1
    fi

    # Check blockchain RPC (optional)
    if curl -s -f -X POST -H "Content-Type: application/json" \
        --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
        "${RPC_URL}" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Blockchain RPC is accessible${NC}"
    else
        echo -e "${YELLOW}⚠️  Blockchain RPC not accessible - smart contract tests will be skipped${NC}"
    fi

    echo ""
    return 0
}

# Function to generate summary report
generate_summary() {
    local summary_file="${RESULTS_DIR}/load_test_summary_${TIMESTAMP}.md"

    echo "# AfriYield Load Testing Summary" > "${summary_file}"
    echo "Generated: $(date)" >> "${summary_file}"
    echo "" >> "${summary_file}"
    echo "## Test Configuration" >> "${summary_file}"
    echo "- Backend URL: ${BASE_URL}" >> "${summary_file}"
    echo "- Frontend URL: ${FRONTEND_URL}" >> "${summary_file}"
    echo "- Blockchain RPC: ${RPC_URL}" >> "${summary_file}"
    echo "" >> "${summary_file}"
    echo "## Test Results" >> "${summary_file}"

    # List all result files
    for result_file in "${RESULTS_DIR}"/*_"${TIMESTAMP}".json; do
        if [ -f "$result_file" ]; then
            test_name=$(basename "$result_file" | sed "s/_${TIMESTAMP}.json//")
            echo "### ${test_name}" >> "${summary_file}"
            echo "\`\`\`json" >> "${summary_file}"
            # Extract key metrics from k6 JSON output
            jq -r '.metrics | to_entries[] | select(.key | test("^(http_req_duration|http_req_failed|data_sent|data_received)$")) | "\(.key): \(.value.rate // .value.avg // .value.value)"' "$result_file" 2>/dev/null || echo "Metrics parsing failed" >> "${summary_file}"
            echo "\`\`\`" >> "${summary_file}"
            echo "" >> "${summary_file}"
        fi
    done

    echo -e "${GREEN}📊 Summary report generated: ${summary_file}${NC}"
}

# Main execution
main() {
    local failed_tests=0

    # Check prerequisites
    if ! command -v k6 &> /dev/null; then
        echo -e "${RED}❌ k6 is not installed. Please install k6 first:${NC}"
        echo "curl -s https://dl.k6.io/key.gpg | sudo apt-key add -"
        echo "sudo apt-get update && sudo apt-get install k6"
        exit 1
    fi

    if ! command -v jq &> /dev/null; then
        echo -e "${RED}❌ jq is not installed. Please install jq for JSON processing.${NC}"
        exit 1
    fi

    # Check if services are running
    if ! check_services; then
        echo -e "${RED}❌ Service availability check failed. Please start required services.${NC}"
        exit 1
    fi

    # Run API load tests
    if run_k6_test "api_load_test" "${LOAD_TESTS_DIR}/api_load_test.js"; then
        echo -e "${GREEN}✅ API load test passed${NC}"
    else
        echo -e "${RED}❌ API load test failed${NC}"
        ((failed_tests++))
    fi

    echo ""

    # Run frontend load tests
    if run_k6_test "frontend_load_test" "${LOAD_TESTS_DIR}/frontend_load_test.js"; then
        echo -e "${GREEN}✅ Frontend load test passed${NC}"
    else
        echo -e "${RED}❌ Frontend load test failed${NC}"
        ((failed_tests++))
    fi

    echo ""

    # Run smart contract load tests (only if RPC is accessible)
    if curl -s -f -X POST -H "Content-Type: application/json" \
        --data '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}' \
        "${RPC_URL}" > /dev/null 2>&1; then

        if run_k6_test "smart_contract_load_test" "${LOAD_TESTS_DIR}/smart_contract_load_test.js"; then
            echo -e "${GREEN}✅ Smart contract load test passed${NC}"
        else
            echo -e "${RED}❌ Smart contract load test failed${NC}"
            ((failed_tests++))
        fi
    else
        echo -e "${YELLOW}⏭️  Skipping smart contract load tests (RPC not accessible)${NC}"
    fi

    echo ""
    echo -e "${BLUE}================================================${NC}"

    # Generate summary report
    generate_summary

    # Final status
    if [ $failed_tests -eq 0 ]; then
        echo -e "${GREEN}🎉 All load tests completed successfully!${NC}"
        echo -e "${GREEN}📊 Check the results in: ${RESULTS_DIR}${NC}"
        exit 0
    else
        echo -e "${RED}❌ ${failed_tests} load test(s) failed${NC}"
        echo -e "${YELLOW}📊 Check the results in: ${RESULTS_DIR}${NC}"
        exit 1
    fi
}

# Run main function
main "$@"