"""
Configuration and constants for AI Yield Engine
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# ENVIRONMENT CONFIGURATION
# ============================================================================

# Blockchain
WEB3_PROVIDER_URL = os.getenv("WEB3_PROVIDER_URL", "http://localhost:8545")
VAULT_ADDRESS = os.getenv("VAULT_ADDRESS", "0x" + "0" * 40)
YIELD_ROUTER_ADDRESS = os.getenv("YIELD_ROUTER_ADDRESS", "0x" + "0" * 40)
RISK_MANAGER_ADDRESS = os.getenv("RISK_MANAGER_ADDRESS", "0x" + "0" * 40)
AI_BOT_PRIVATE_KEY = os.getenv("AI_BOT_PRIVATE_KEY", "0x" + "0" * 64)

# Redis
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

# API Keys
COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "")
YEARN_FINANCE_API = os.getenv("YEARN_FINANCE_API", "https://api.yearn.finance")

# ============================================================================
# ALLOCATION DEFAULTS
# ============================================================================

DEFAULT_ALLOCATION = {
    "staking": 0.60,      # 60% ETH staking
    "lending": 0.30,      # 30% lending protocols
    "lp": 0.10            # 10% liquidity provision
}

ALLOCATION_BUFFER = 0.02  # 2% buffer for switching costs

# ============================================================================
# CONSTRAINT LIMITS
# ============================================================================

CONSTRAINTS = {
    "max_staking": 0.80,          # Maximum 80% to staking
    "max_lending": 0.50,          # Maximum 50% to lending
    "max_lp": 0.30,               # Maximum 30% to LP
    "min_health_factor": 1.5,     # Minimum liquidation health
    "max_single_position": 0.40   # Max 40% in single protocol
}

# ============================================================================
# OPTIMIZATION THRESHOLDS
# ============================================================================

OPTIMIZATION = {
    "apy_difference_threshold": 0.05,    # 0.5% APY difference triggers rebalance
    "volatility_threshold": 0.35,        # 35% volatility triggers defensive mode
    "min_rebalance_interval": 3600,      # 1 hour minimum between rebalances
    "allocation_change_threshold": 0.05, # 5% change triggers action
    "performance_window": 7 * 24 * 3600  # 7 days for performance tracking
}

# ============================================================================
# RISK MANAGEMENT
# ============================================================================

RISK_LEVELS = {
    1: {"name": "Conservative", "max_yield": 0.15},     # ≤15% APY yield farms
    2: {"name": "Moderate", "max_yield": 0.25},         # ≤25% APY
    3: {"name": "Aggressive", "max_yield": 0.50},       # ≤50% APY
    4: {"name": "Very Aggressive", "max_yield": 1.00},  # ≤100% APY
    5: {"name": "Maximum Risk", "max_yield": 10.00}     # ≤1000% APY (yield farms)
}

LIQUIDATION_RISK_THRESHOLDS = {
    "safe": 2.0,          # >2.0x health factor
    "warning": 1.5,       # 1.5-2.0x
    "critical": 1.0,      # <1.5x
    "liquidation": 0.0    # <1.0x
}

# ============================================================================
# MARKET DATA SOURCES
# ============================================================================

MARKET_DATA_SOURCES = {
    "staking_apy": "lido",                    # Lido ETH staking
    "lending_apy": ["aave", "compound"],      # Multi-source lending
    "lp_apy": ["uniswap", "curve"],           # DEX liquidity
    "tvl_data": "defillama",                  # DefiLlama TVL
    "price_feed": "coingecko"                 # Price data
}

# ============================================================================
# ML MODEL CONFIGURATION
# ============================================================================

ML_CONFIG = {
    "enabled": False,                         # Enable ML predictions (Phase 3.2)
    "model_type": "gradient_boosting",        # XGBoost or similar
    "features": [
        "apy_staking", "apy_lending", "apy_lp",
        "tvl_staking", "tvl_lending", "tvl_lp",
        "eth_price_change", "market_volatility",
        "liquidation_risk", "gas_price",
        "day_of_week", "hour_of_day"
    ],
    "lookback_period": 90,                    # 90 days training data
    "prediction_horizon": 7 * 24 * 3600,      # Predict 7 days ahead
    "confidence_threshold": 0.75              # 75% confidence for action
}

# ============================================================================
# MONITORING & ALERTS
# ============================================================================

MONITORING = {
    "update_interval": 300,                   # Check market data every 5 minutes
    "rebalance_check_interval": 3600,         # Check rebalance every hour
    "performance_reporting_interval": 24 * 3600,  # Daily reports
    "alert_email": os.getenv("ALERT_EMAIL", ""),
    "alert_telegram": os.getenv("ALERT_TELEGRAM_BOT", ""),
    "alert_discord": os.getenv("ALERT_DISCORD_WEBHOOK", "")
}

# ============================================================================
# LOGGING
# ============================================================================

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "/app/logs/ai-engine.log")

# ============================================================================
# STRATEGY PARAMETERS
# ============================================================================

STRATEGIES = {
    "conservative": {
        "allocation": {"staking": 0.70, "lending": 0.20, "lp": 0.10},
        "rebalance_threshold": 0.03,
        "max_volatility": 0.25,
        "risk_level": 1
    },
    "balanced": {
        "allocation": {"staking": 0.60, "lending": 0.30, "lp": 0.10},
        "rebalance_threshold": 0.05,
        "max_volatility": 0.35,
        "risk_level": 2
    },
    "aggressive": {
        "allocation": {"staking": 0.40, "lending": 0.40, "lp": 0.20},
        "rebalance_threshold": 0.08,
        "max_volatility": 0.50,
        "risk_level": 3
    }
}

# ============================================================================
# API RATE LIMITS
# ============================================================================

RATE_LIMITS = {
    "coingecko": 10,           # 10 requests per minute
    "yearn": 30,               # 30 requests per minute
    "defi_llama": 20,          # 20 requests per minute
    "on_chain": 5              # 5 on-chain calls per minute
}

# ============================================================================
# PERSISTENCE
# ============================================================================

DATA_PERSISTENCE = {
    "enabled": True,
    "backend": "redis",                       # Redis for real-time, DB for history
    "history_db": os.getenv("HISTORY_DB", "sqlite:///ai_engine.db"),
    "cache_ttl": 300,                         # 5 minute cache
    "history_retention": 365 * 24 * 3600      # 1 year history
}
