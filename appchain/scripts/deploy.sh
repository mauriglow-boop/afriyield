#!/bin/bash
# Phase 1: AfriYield Chain - Deployment Script

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$(dirname "$(dirname "$SCRIPT_DIR")")")"
CHAIN_ID="afriyield-1"
DOCKER_COMPOSE_FILE="$SCRIPT_DIR/../docker-compose.yml"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}🚀 AfriYield Chain - Deployment${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""

# Function: Check prerequisites
check_prerequisites() {
    echo -e "${YELLOW}[1/5] Checking prerequisites...${NC}"
    
    local deps=("docker" "docker-compose" "curl")
    
    for dep in "${deps[@]}"; do
        if ! command -v $dep &> /dev/null; then
            echo -e "${RED}✗ $dep is required but not installed.${NC}"
            exit 1
        fi
    done
    
    echo -e "${GREEN}✓ All prerequisites met${NC}"
    echo ""
}

# Function: Stop existing containers
stop_containers() {
    echo -e "${YELLOW}[2/5] Stopping existing containers...${NC}"
    
    if [ -f "$DOCKER_COMPOSE_FILE" ]; then
        docker-compose -f $DOCKER_COMPOSE_FILE down 2>/dev/null || true
        echo -e "${GREEN}✓ Containers stopped${NC}"
    fi
    
    echo ""
}

# Function: Start services
start_services() {
    echo -e "${YELLOW}[3/5] Starting services...${NC}"
    
    cd "$(dirname "$DOCKER_COMPOSE_FILE")"
    
    docker-compose up -d
    
    echo -e "${GREEN}✓ Services started${NC}"
    echo ""
}

# Function: Wait for services
wait_for_services() {
    echo -e "${YELLOW}[4/5] Waiting for services to be ready...${NC}"
    
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        echo -n "."
        
        # Check if node is ready
        if curl -s http://localhost:26657/status > /dev/null 2>&1; then
            echo ""
            echo -e "${GREEN}✓ Services are ready${NC}"
            return 0
        fi
        
        sleep 1
        ((attempt++))
    done
    
    echo ""
    echo -e "${RED}✗ Services did not start in time${NC}"
    exit 1
}

# Function: Verify deployment
verify_deployment() {
    echo -e "${YELLOW}[5/5] Verifying deployment...${NC}"
    
    # Check node status
    local node_status=$(curl -s http://localhost:26657/status | grep -o '"catching_up":false' || echo "")
    
    if [ -z "$node_status" ]; then
        echo -e "${YELLOW}⚠ Node is still syncing (this is normal for new chains)${NC}"
    else
        echo -e "${GREEN}✓ Node is synced${NC}"
    fi
    
    # Get node info
    local node_id=$(curl -s http://localhost:26657/status | grep -o '"id":"[^"]*"' | head -1 | cut -d'"' -f4)
    
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║         Deployment Successful!                    ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "Chain ID: $CHAIN_ID"
    echo "Node ID: $node_id"
    echo ""
    echo "Service URLs:"
    echo "  • RPC: http://localhost:26657"
    echo "  • REST API: http://localhost:1317"
    echo "  • gRPC: localhost:9090"
    echo "  • EVM RPC: http://localhost:8545"
    echo "  • Prometheus: http://localhost:9090"
    echo "  • Grafana: http://localhost:3000"
    echo ""
}

# Main execution
main() {
    check_prerequisites
    stop_containers
    start_services
    wait_for_services
    verify_deployment
    
    echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}✓ Phase 1 Deployment Complete!${NC}"
    echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
}

# Run main
main "$@"
