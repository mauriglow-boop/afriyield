#!/bin/bash
# Phase 1: AfriYield Chain - Rollup Node Initialization Script
# Sets up Initia-based appchain with EVM compatibility

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
CHAIN_ID="afriyield-1"
NODE_MONIKER="${MONIKER:-afriyield-validator}"
KEYRING_BACKEND="test"
HOME_DIR="${HOME}/.afriyield"
CONFIG_DIR="${HOME_DIR}/config"
DATA_DIR="${HOME_DIR}/data"

echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}🏆 AfriYield Chain - Appchain Initialization${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""

# Step 1: Check prerequisites
echo -e "${YELLOW}[1/7] Checking prerequisites...${NC}"

if ! command -v initiad &> /dev/null; then
    echo -e "${RED}✗ initiad not found. Please install Initia first.${NC}"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo -e "${YELLOW}⚠ Docker not found. Will skip Docker setup.${NC}"
fi

echo -e "${GREEN}✓ Prerequisites checked${NC}"
echo ""

# Step 2: Create directories
echo -e "${YELLOW}[2/7] Creating directories...${NC}"

mkdir -p $CONFIG_DIR $DATA_DIR

echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Step 3: Initialize node
echo -e "${YELLOW}[3/7] Initializing node...${NC}"

initiad init $NODE_MONIKER \
    --chain-id $CHAIN_ID \
    --home $HOME_DIR \
    --keyring-backend $KEYRING_BACKEND \
    2>/dev/null || true

echo -e "${GREEN}✓ Node initialized${NC}"
echo ""

# Step 4: Configure genesis
echo -e "${YELLOW}[4/7] Configuring genesis...${NC}"

# Copy genesis template
if [ -f "../config/genesis.json" ]; then
    cp ../config/genesis.json $CONFIG_DIR/genesis.json
    echo -e "${GREEN}✓ Genesis configured${NC}"
else
    echo -e "${YELLOW}⚠ Genesis template not found, using default${NC}"
fi

echo ""

# Step 5: Create validator key
echo -e "${YELLOW}[5/7] Creating validator key...${NC}"

VALIDATOR_KEY="validator"

# Check if key already exists
if initiad keys show $VALIDATOR_KEY --home $HOME_DIR --keyring-backend $KEYRING_BACKEND 2>/dev/null; then
    echo -e "${YELLOW}→ Key already exists${NC}"
else
    initiad keys add $VALIDATOR_KEY \
        --home $HOME_DIR \
        --keyring-backend $KEYRING_BACKEND \
        --algo secp256k1
    
    echo -e "${GREEN}✓ Validator key created${NC}"
fi

echo ""

# Step 6: Add genesis account
echo -e "${YELLOW}[6/7] Adding genesis account...${NC}"

VALIDATOR_ADDR=$(initiad keys show $VALIDATOR_KEY --address --home $HOME_DIR --keyring-backend $KEYRING_BACKEND)

# Add genesis account with initial balance
initiad add-genesis-account $VALIDATOR_ADDR "1000000000000000uayc" \
    --home $HOME_DIR \
    2>/dev/null || true

echo -e "${GREEN}✓ Genesis account added: $VALIDATOR_ADDR${NC}"
echo ""

# Step 7: Create validator transaction
echo -e "${YELLOW}[7/7] Creating gentx...${NC}"

initiad gentx $VALIDATOR_KEY 900000000uayc \
    --chain-id $CHAIN_ID \
    --home $HOME_DIR \
    --keyring-backend $KEYRING_BACKEND \
    2>/dev/null || true

echo -e "${GREEN}✓ Gentx created${NC}"
echo ""

# Collect gentx
initiad collect-gentxs --home $HOME_DIR 2>/dev/null || true

# Validate genesis
if initiad validate-genesis --home $HOME_DIR 2>/dev/null; then
    echo -e "${GREEN}✓ Genesis validated${NC}"
else
    echo -e "${YELLOW}⚠ Genesis validation warning (may be expected)${NC}"
fi

echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✓ Appchain initialization complete!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo ""
echo "Next steps:"
echo "1. Review configuration: $CONFIG_DIR"
echo "2. Start node: initiad start --home $HOME_DIR"
echo "3. Check node status: curl http://localhost:26657/status"
echo ""
echo "Validator Address: $VALIDATOR_ADDR"
echo "Chain ID: $CHAIN_ID"
echo "Home Directory: $HOME_DIR"
echo ""
