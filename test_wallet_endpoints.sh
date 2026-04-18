#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

API_URL="http://127.0.0.1:8000/api"

echo -e "${YELLOW}=== AfriYield Wallet Endpoints Test ===${NC}\n"

# Step 1: Wallet login to get token
echo -e "${YELLOW}[1/4] Testing Wallet Login...${NC}"

# Generate a test signature (in reality, this would be signed by MetaMask)
# For testing purposes, we'll use a pre-signed message
TEST_ADDRESS="0x1234567890123456789012345678901234567890"
TEST_MESSAGE="Sign in to AfriYield with address $TEST_ADDRESS"
TEST_SIGNATURE="0x1234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890"

LOGIN_RESPONSE=$(curl -s -X POST "$API_URL/auth/wallet-login/" \
  -H "Content-Type: application/json" \
  -d "{
    \"ethereum_address\": \"$TEST_ADDRESS\",
    \"signature\": \"$TEST_SIGNATURE\",
    \"message\": \"$TEST_MESSAGE\"
  }")

echo "Response: $LOGIN_RESPONSE"

# Extract token from response
TOKEN=$(echo "$LOGIN_RESPONSE" | grep -o '"token":"[^"]*' | cut -d'"' -f4)

if [ -z "$TOKEN" ]; then
  echo -e "${RED}✗ Failed to get token from wallet login${NC}"
  echo "Response was: $LOGIN_RESPONSE"
  exit 1
fi

echo -e "${GREEN}✓ Wallet login successful${NC}"
echo "Token: ${TOKEN:0:20}..."

# Step 2: Test Deposit endpoint
echo -e "\n${YELLOW}[2/4] Testing Deposit Endpoint...${NC}"

DEPOSIT_RESPONSE=$(curl -s -X POST "$API_URL/deposit/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 10.5,
    "asset": "ETH",
    "payment_method": "crypto"
  }')

echo "Response: $DEPOSIT_RESPONSE"

if echo "$DEPOSIT_RESPONSE" | grep -q '"error"'; then
  echo -e "${RED}✗ Deposit endpoint error${NC}"
else
  echo -e "${GREEN}✓ Deposit endpoint working${NC}"
fi

# Step 3: Test Withdraw endpoint
echo -e "\n${YELLOW}[3/4] Testing Withdraw Endpoint...${NC}"

WITHDRAW_RESPONSE=$(curl -s -X POST "$API_URL/withdraw/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 5.0,
    "asset": "ETH",
    "wallet_address": "0xabcdefabcdefabcdefabcdefabcdefabcdefabcd"
  }')

echo "Response: $WITHDRAW_RESPONSE"

if echo "$WITHDRAW_RESPONSE" | grep -q '"error"'; then
  echo -e "${RED}✗ Withdraw endpoint error${NC}"
else
  echo -e "${GREEN}✓ Withdraw endpoint working${NC}"
fi

# Step 4: Test Transfer endpoint
echo -e "\n${YELLOW}[4/4] Testing Transfer Endpoint...${NC}"

TRANSFER_RESPONSE=$(curl -s -X POST "$API_URL/wallet/transfer/" \
  -H "Authorization: Token $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 2.5,
    "asset": "ETH",
    "to_address": "0xabcdefabcdefabcdefabcdefabcdefabcdefabcd"
  }')

echo "Response: $TRANSFER_RESPONSE"

if echo "$TRANSFER_RESPONSE" | grep -q '"error"'; then
  echo -e "${RED}✗ Transfer endpoint error${NC}"
else
  echo -e "${GREEN}✓ Transfer endpoint working${NC}"
fi

echo -e "\n${YELLOW}=== Test Complete ===${NC}"
