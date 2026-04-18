# AfriYield AI Engine Production Configuration

# Server Configuration
HOST=0.0.0.0
PORT=8001
WORKERS=4
MAX_REQUESTS_PER_WORKER=1000
WORKER_TIMEOUT=300

# Environment
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Database
DATABASE_URL=postgresql://ai_prod:your-db-password@db.afriyield.com:5432/ai_prod
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_RECYCLE=3600

# Redis Configuration
REDIS_URL=redis://redis.afriyield.com:6379/3
REDIS_POOL_SIZE=10
CACHE_TTL=3600

# External APIs
INFURA_PROJECT_ID=your-infura-project-id
COINGECKO_API_KEY=your-coingecko-api-key
ETHERSCAN_API_KEY=your-etherscan-api-key

# Model Configuration
MODEL_CACHE_DIR=/home/ai/models
ENABLE_MODEL_PERSISTENCE=true
MODEL_UPDATE_INTERVAL=3600

# Optimization Settings
MAX_OPTIMIZATION_TIME=30
RISK_TOLERANCE_DEFAULT=0.5
MIN_ALLOCATION=0.01
MAX_ALLOCATION=0.8
REBALANCE_THRESHOLD=0.05

# Protocols Configuration
SUPPORTED_PROTOCOLS=lido,aave,uniswap,compound,curve,yearn,balancer
DEFAULT_PROTOCOLS=lido,aave,uniswap

# Risk Assessment
RISK_UPDATE_INTERVAL=300
VOLATILITY_WINDOW=30
MAX_PORTFOLIO_RISK=0.8

# API Configuration
API_KEY=your-ai-api-key
ALLOWED_IPS=backend.afriyield.com,localhost,127.0.0.1
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60

# Monitoring
PROMETHEUS_ENABLED=true
METRICS_PORT=8002
HEALTH_CHECK_INTERVAL=30

# Logging
LOG_FILE=/home/ai/logs/ai_engine.log
LOG_MAX_SIZE=100MB
LOG_BACKUP_COUNT=5

# Security
ENABLE_HTTPS=false
SSL_CERT_PATH=
SSL_KEY_PATH=

# Performance
ENABLE_PROFILING=false
MEMORY_LIMIT=2GB
CPU_LIMIT=2

# Backup
BACKUP_ENABLED=true
BACKUP_INTERVAL=86400
BACKUP_RETENTION=30

# Notifications
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
EMAIL_NOTIFICATIONS=true
EMAIL_RECIPIENTS=dev@afriyield.com,ai@afriyield.com