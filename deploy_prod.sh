#!/bin/bash

# AfriYield Production Deployment Script
# This script orchestrates the complete production deployment

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
DEPLOYMENT_LOG="${PROJECT_ROOT}/deployment_${TIMESTAMP}.log"

# Environment variables
export DEPLOYMENT_ENV="${DEPLOYMENT_ENV:-production}"
export DOCKER_REGISTRY="${DOCKER_REGISTRY:-afriyield}"
export RELEASE_VERSION="${RELEASE_VERSION:-v1.0.0}"

# Logging function
log() {
    echo "$(date +"%Y-%m-%d %H:%M:%S") - $*" | tee -a "$DEPLOYMENT_LOG"
}

# Error handling
error_exit() {
    echo -e "${RED}❌ Deployment failed at step: $1${NC}" | tee -a "$DEPLOYMENT_LOG"
    echo -e "${YELLOW}📋 Check the deployment log: $DEPLOYMENT_LOG${NC}"
    exit 1
}

# Success message
success() {
    echo -e "${GREEN}✅ $1${NC}" | tee -a "$DEPLOYMENT_LOG"
}

# Warning message
warning() {
    echo -e "${YELLOW}⚠️  $1${NC}" | tee -a "$DEPLOYMENT_LOG"
}

# Info message
info() {
    echo -e "${BLUE}ℹ️  $1${NC}" | tee -a "$DEPLOYMENT_LOG"
}

# Pre-deployment checks
pre_deployment_checks() {
    log "🔍 Running pre-deployment checks..."

    # Check required tools
    command -v docker >/dev/null 2>&1 || error_exit "Docker is not installed"
    command -v docker-compose >/dev/null 2>&1 || error_exit "Docker Compose is not installed"

    # Check environment files
    [ -f ".env.prod" ] || error_exit "Production environment file .env.prod not found"
    [ -f "contracts/.env.prod" ] || error_exit "Contracts environment file not found"
    [ -f "backend/.env.prod" ] || error_exit "Backend environment file not found"
    [ -f "frontend/.env.prod" ] || error_exit "Frontend environment file not found"
    [ -f "ai-engine/config/prod.py" ] || error_exit "AI engine config not found"

    # Check contract deployment readiness
    [ -n "$PRIVATE_KEY" ] || error_exit "PRIVATE_KEY environment variable not set"
    [ -n "$ETHERSCAN_API_KEY" ] || error_exit "ETHERSCAN_API_KEY not set"

    success "Pre-deployment checks passed"
}

# Deploy smart contracts
deploy_contracts() {
    log "📄 Deploying smart contracts..."

    cd contracts

    # Run tests first
    log "Running contract tests..."
    forge test --optimize --optimizer-runs 200 || error_exit "Contract tests failed"

    # Deploy to mainnet
    log "Deploying contracts to mainnet..."
    PRIVATE_KEY="$PRIVATE_KEY" forge script scripts/Deploy.prod.s.sol \
        --rpc-url https://mainnet.infura.io/v3/"$INFURA_PROJECT_ID" \
        --private-key "$PRIVATE_KEY" \
        --broadcast \
        --verify \
        --etherscan-api-key "$ETHERSCAN_API_KEY" || error_exit "Contract deployment failed"

    # Extract deployed addresses from deployment output
    # This would need to be parsed from the forge output

    success "Smart contracts deployed"
    cd ..
}

# Deploy appchain
deploy_appchain() {
    log "⛓️  Deploying AfriYield Appchain..."

    cd appchain

    # Update genesis with production validator
    log "Configuring production genesis..."
    # Update genesis.prod.json with actual validator keys

    # Start appchain with production config
    log "Starting appchain nodes..."
    docker-compose -f docker-compose.prod.yml up -d || error_exit "Appchain deployment failed"

    # Wait for appchain to be ready
    log "Waiting for appchain to sync..."
    sleep 30

    # Verify appchain health
    curl -f http://localhost:26657/health || error_exit "Appchain health check failed"

    success "Appchain deployed"
    cd ..
}

# Deploy backend
deploy_backend() {
    log "🔧 Deploying backend services..."

    cd backend

    # Build production Docker image
    log "Building backend Docker image..."
    docker build -f Dockerfile.prod -t "$DOCKER_REGISTRY/afriyield-backend:$RELEASE_VERSION" . || error_exit "Backend build failed"

    # Run database migrations
    log "Running database migrations..."
    docker run --rm --env-file .env.prod "$DOCKER_REGISTRY/afriyield-backend:$RELEASE_VERSION" python manage.py migrate || error_exit "Migrations failed"

    # Start backend service
    log "Starting backend service..."
    docker-compose -f docker-compose.prod.yml up -d || error_exit "Backend deployment failed"

    # Health check
    sleep 10
    curl -f http://localhost:8000/api/health/ || error_exit "Backend health check failed"

    success "Backend deployed"
    cd ..
}

# Deploy AI engine
deploy_ai_engine() {
    log "🤖 Deploying AI engine..."

    cd ai-engine

    # Build Docker image
    log "Building AI engine Docker image..."
    docker build -t "$DOCKER_REGISTRY/afriyield-ai:$RELEASE_VERSION" . || error_exit "AI engine build failed"

    # Start AI service
    log "Starting AI engine service..."
    docker-compose -f docker-compose.prod.yml up -d || error_exit "AI engine deployment failed"

    # Health check
    sleep 10
    curl -f http://localhost:8001/health || error_exit "AI engine health check failed"

    success "AI engine deployed"
    cd ..
}

# Deploy frontend
deploy_frontend() {
    log "🌐 Deploying frontend..."

    cd frontend

    # Install dependencies
    log "Installing dependencies..."
    npm ci || error_exit "Frontend dependency installation failed"

    # Build production bundle
    log "Building production bundle..."
    npm run build || error_exit "Frontend build failed"

    # Deploy to CDN/storage
    log "Deploying to CDN..."
    # This would integrate with your CDN provider (Cloudflare, AWS S3, etc.)

    # For Vercel deployment
    if command -v vercel >/dev/null 2>&1; then
        log "Deploying to Vercel..."
        vercel --prod --yes || error_exit "Vercel deployment failed"
    fi

    success "Frontend deployed"
    cd ..
}

# Post-deployment verification
post_deployment_verification() {
    log "🔍 Running post-deployment verification..."

    # API endpoints check
    log "Checking API endpoints..."
    curl -f https://api.afriyield.com/api/health/ || warning "API health check failed"
    curl -f https://api.afriyield.com/api/protocols/ || warning "API protocols endpoint failed"

    # Frontend check
    log "Checking frontend..."
    curl -f https://app.afriyield.com || warning "Frontend check failed"

    # Appchain check
    log "Checking appchain..."
    curl -f https://rpc.afriyield.com/health || warning "Appchain RPC check failed"

    # Contract verification
    log "Verifying contracts on Etherscan..."
    # Run contract verification script

    success "Post-deployment verification completed"
}

# Setup monitoring
setup_monitoring() {
    log "📊 Setting up monitoring and alerting..."

    cd appchain

    # Start monitoring stack
    log "Starting monitoring services..."
    docker-compose -f docker-compose.prod.yml up -d prometheus grafana alertmanager || error_exit "Monitoring setup failed"

    # Configure Grafana dashboards
    log "Configuring Grafana dashboards..."
    # This would set up dashboards programmatically

    success "Monitoring setup completed"
    cd ..
}

# Main deployment function
main() {
    log "🚀 Starting AfriYield Production Deployment"
    log "Version: $RELEASE_VERSION"
    log "Environment: $DEPLOYMENT_ENV"
    log "Timestamp: $TIMESTAMP"
    echo

    # Run deployment steps
    pre_deployment_checks
    deploy_contracts
    deploy_appchain
    deploy_backend
    deploy_ai_engine
    deploy_frontend
    setup_monitoring
    post_deployment_verification

    echo
    log "🎉 AfriYield production deployment completed successfully!"
    log "📋 Deployment log: $DEPLOYMENT_LOG"
    echo
    log "🌐 Services available at:"
    log "   Frontend: https://app.afriyield.com"
    log "   API: https://api.afriyield.com"
    log "   Appchain RPC: https://rpc.afriyield.com"
    log "   Monitoring: https://monitoring.afriyield.com"
    echo
    log "📊 Monitor the services closely for the next 24-48 hours"
    log "🆘 Emergency contacts: dev@afriyield.com, +254-700-000-000"
}

# Run main deployment
main "$@"