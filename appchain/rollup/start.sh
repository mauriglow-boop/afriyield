#!/bin/bash
# AfriYield Chain - Start Node Script

set -e

CHAIN_ID="afriyield-1"
HOME_DIR="${HOME}/.afriyield"
RPC_PORT="${RPC_PORT:-26657}"
P2P_PORT="${P2P_PORT:-26656}"
GRPC_PORT="${GRPC_PORT:-9090}"
REST_PORT="${REST_PORT:-1317}"

echo "Starting AfriYield Chain node..."
echo "Chain ID: $CHAIN_ID"
echo "RPC Port: $RPC_PORT"
echo "P2P Port: $P2P_PORT"
echo ""

initiad start \
    --home $HOME_DIR \
    --rpc.laddr tcp://0.0.0.0:$RPC_PORT \
    --p2p.laddr tcp://0.0.0.0:$P2P_PORT \
    --grpc.address 0.0.0.0:$GRPC_PORT \
    --api.address tcp://0.0.0.0:$REST_PORT
