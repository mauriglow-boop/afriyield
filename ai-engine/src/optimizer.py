"""
Yield Optimizer - Main AI optimization engine
"""

import logging
from typing import Dict, Tuple, Optional, List
from datetime import datetime, timedelta
import numpy as np
from src.config import (
    DEFAULT_ALLOCATION, CONSTRAINTS, OPTIMIZATION, 
    STRATEGIES, ML_CONFIG, ALLOCATION_BUFFER
)
from src.data_fetcher import MarketDataFetcher
from src.risk_scorer import RiskScorer

logger = logging.getLogger(__name__)


class YieldOptimizer:
    """Main optimization engine for yield allocation"""
    
    def __init__(self, risk_scorer: Optional[RiskScorer] = None):
        """Initialize optimizer"""
        self.data_fetcher = MarketDataFetcher()
        self.risk_scorer = risk_scorer or RiskScorer(CONSTRAINTS)
        self.current_allocation = DEFAULT_ALLOCATION.copy()
        self.optimization_history = []
        self.last_rebalance = None
        self.current_market_data = {}
        self.strategy_performance = {}
    
    # ========================================================================
    # MARKET DATA OPERATIONS
    # ========================================================================
    
    def fetch_market_data(self) -> Dict:
        """Fetch all market data"""
        logger.info("Fetching market data...")
        self.current_market_data = self.data_fetcher.fetch_all_market_data()
        return self.current_market_data
    
    def get_apy_data(self) -> Dict[str, float]:
        """Get current APY data across all strategies"""
        apy_data = self.data_fetcher.aggregate_apy()
        return {
            "staking": apy_data.get("staking_apy", 3.5),
            "lending": apy_data.get("lending_apy", 2.0),
            "lp": apy_data.get("lp_apy", 4.0),
            "timestamp": datetime.now().isoformat()
        }
    
    def get_market_conditions(self) -> Dict:
        """Get current market conditions"""
        data = self.current_market_data
        
        try:
            volatility = data.get("volatility", {}).get("volatility_30d", 0.35)
            gas_price = data.get("gas_price", {}).get("standard_gas_gwei", 50)
            
            # Simple trend indicator
            price_change = data.get("eth_price", {}).get("change_24h", 0)
            if price_change > 2:
                trend = "bullish"
            elif price_change < -2:
                trend = "bearish"
            else:
                trend = "neutral"
            
            return self.risk_scorer.assess_market_risk(volatility, gas_price, trend)
        except Exception as e:
            logger.error(f"Error getting market conditions: {e}")
            return self.risk_scorer.assess_market_risk(0.35, 50, "neutral")
    
    # ========================================================================
    # OPTIMIZATION ALGORITHMS
    # ========================================================================
    
    def calculate_allocation_v1_rules(self, apy_data: Dict[str, float]) -> Dict[str, float]:
        """
        Version 1: Rule-based optimization
        Simple heuristic approach
        """
        allocation = DEFAULT_ALLOCATION.copy()
        
        staking_apy = apy_data.get("staking", 3.5)
        lending_apy = apy_data.get("lending", 2.0)
        lp_apy = apy_data.get("lp", 4.0)
        
        apy_buffer = OPTIMIZATION["apy_difference_threshold"]
        
        # Rule 1: If lending APY is significantly higher, allocate more to lending
        if lending_apy > staking_apy + apy_buffer:
            allocation["lending"] = min(
                CONSTRAINTS["max_lending"],
                DEFAULT_ALLOCATION["lending"] + 0.10
            )
            allocation["staking"] = min(
                CONSTRAINTS["max_staking"],
                1.0 - allocation["lending"] - allocation["lp"]
            )
        
        # Rule 2: If LP APY is highest, allocate more to LP
        if lp_apy > staking_apy + apy_buffer and lp_apy > lending_apy + apy_buffer:
            allocation["lp"] = min(
                CONSTRAINTS["max_lp"],
                DEFAULT_ALLOCATION["lp"] + 0.05
            )
            # Rebalance others
            ratio = (allocation["staking"] + allocation["lending"]) / (1.0 - allocation["lp"])
            allocation["staking"] = (allocation["staking"] / ratio) * (1.0 - allocation["lp"])
            allocation["lending"] = (allocation["lending"] / ratio) * (1.0 - allocation["lp"])
        
        # Rule 3: If staking is most stable and safe, keep it as base
        # (Already in default allocation)
        
        # Normalize
        total = sum(allocation.values())
        allocation = {k: v / total for k, v in allocation.items()}
        
        return allocation
    
    def calculate_allocation_v2_ml_ready(
        self,
        apy_data: Dict[str, float],
        market_conditions: Dict,
        historical_data: Optional[List[Dict]] = None
    ) -> Dict[str, float]:
        """
        Version 2: ML-ready optimization
        Prepares for future ML model integration
        """
        # For now, use enhanced rule-based system
        allocation = self.calculate_allocation_v1_rules(apy_data)
        
        # Volatility adjustment
        volatility_score = market_conditions.get("volatility", {}).get("score", 0.5)
        
        if volatility_score > 0.7:  # High volatility
            # Reduce risky positions (LP) and increase staking
            allocation["staking"] = min(
                CONSTRAINTS["max_staking"],
                allocation["staking"] + 0.05
            )
            allocation["lp"] = max(0, allocation["lp"] - 0.05)
            
            # Normalize
            total = sum(allocation.values())
            allocation = {k: v / total for k, v in allocation.items()}
        
        elif volatility_score < 0.3:  # Low volatility, risk-on
            # Can take more risk
            allocation["lp"] = min(
                CONSTRAINTS["max_lp"],
                allocation["lp"] + 0.02
            )
            allocation["lending"] = min(
                CONSTRAINTS["max_lending"],
                allocation["lending"] + 0.02
            )
            allocation["staking"] = max(0, 1.0 - allocation["lending"] - allocation["lp"])
        
        return allocation
    
    def calculate_optimal_allocation(
        self,
        market_data: Optional[Dict] = None,
        strategy: str = "balanced"
    ) -> Dict[str, float]:
        """
        Calculate optimal allocation
        
        Args:
            market_data: Current market data
            strategy: Strategy name (conservative/balanced/aggressive)
        """
        if market_data is None:
            market_data = self.current_market_data
        
        # Get APY data
        apy_data = self.get_apy_data()
        market_conditions = self.get_market_conditions()
        
        # Use strategy
        if strategy in STRATEGIES:
            base_allocation = STRATEGIES[strategy]["allocation"].copy()
        else:
            base_allocation = DEFAULT_ALLOCATION.copy()
        
        # Apply optimizations
        if ML_CONFIG.get("enabled", False):
            optimized = self.calculate_allocation_v2_ml_ready(apy_data, market_conditions)
        else:
            optimized = self.calculate_allocation_v1_rules(apy_data)
        
        # Blend strategy and optimization
        allocation = {
            k: base_allocation[k] * 0.3 + optimized[k] * 0.7
            for k in base_allocation.keys()
        }
        
        # Validate
        is_valid, reason, risk_score = self.risk_scorer.validate_allocation(
            allocation.get("staking", 0),
            allocation.get("lending", 0),
            allocation.get("lp", 0)
        )
        
        if not is_valid:
            logger.warning(f"Invalid allocation, using default: {reason}")
            allocation = DEFAULT_ALLOCATION.copy()
        
        return allocation
    
    # ========================================================================
    # RISK DETECTION
    # ========================================================================
    
    def detect_risks(self, market_data: Optional[Dict] = None) -> Dict:
        """Detect market and portfolio risks"""
        if market_data is None:
            market_data = self.current_market_data
        
        # Market risk
        market_conditions = self.get_market_conditions()
        
        # Allocation risk
        allocation = self.current_allocation
        is_valid, reason, allocation_risk = self.risk_scorer.validate_allocation(
            allocation.get("staking", 0),
            allocation.get("lending", 0),
            allocation.get("lp", 0)
        )
        
        # Estimate health factor from market conditions
        overall_score = market_conditions.get("overall_score", 0.5)
        health_factor = max(1.0, min(3.0, 3.0 - overall_score * 2.0))
        liquidation_level, liquidation_risk = self.risk_scorer.check_liquidation_risk(health_factor)

        # Strategy risk estimates built from live APY data
        apy_data = self.get_apy_data()
        strategy_risks = {
            "staking": min(1.0, 0.05 + apy_data.get("staking", 0) / 100),
            "lending": min(1.0, 0.1 + apy_data.get("lending", 0) / 100),
            "lp": min(1.0, 0.15 + apy_data.get("lp", 0) / 100)
        }

        portfolio_risk = self.risk_scorer.calculate_portfolio_risk(
            allocation,
            market_conditions,
            strategy_risks,
            health_factor
        )

        return {
            "market_conditions": market_conditions,
            "allocation": {
                "valid": is_valid,
                "reason": reason,
                "risk_score": allocation_risk
            },
            "liquidation": {
                "status": liquidation_level,
                "risk_score": liquidation_risk
            },
            "portfolio_risk": portfolio_risk,
            "timestamp": datetime.now().isoformat()
        }
    
    # ========================================================================
    # REBALANCING LOGIC
    # ========================================================================
    
    def should_rebalance(self, target_allocation: Dict[str, float]) -> Tuple[bool, str]:
        """
        Determine if rebalancing is needed
        
        Returns:
            (should_rebalance, reason)
        """
        # Check minimum time between rebalances
        if self.last_rebalance:
            time_since_rebalance = (datetime.now() - self.last_rebalance).total_seconds()
            if time_since_rebalance < OPTIMIZATION["min_rebalance_interval"]:
                return False, "Minimum rebalance interval not met"
        
        # Check allocation change threshold
        current = self.current_allocation
        changes = {
            "staking": abs(current.get("staking", 0) - target_allocation.get("staking", 0)),
            "lending": abs(current.get("lending", 0) - target_allocation.get("lending", 0)),
            "lp": abs(current.get("lp", 0) - target_allocation.get("lp", 0))
        }
        
        max_change = max(changes.values())
        threshold = OPTIMIZATION["allocation_change_threshold"]
        
        if max_change < threshold:
            return False, f"Allocation change {max_change*100:.1f}% below threshold {threshold*100:.0f}%"
        
        return True, f"Rebalance needed: {max_change*100:.1f}% change detected"
    
    def plan_rebalance(self, target_allocation: Dict[str, float]) -> Dict:
        """
        Plan rebalancing operations
        
        Returns:
            dict with rebalance plan details
        """
        current = self.current_allocation
        
        moves = {}
        for strategy in ["staking", "lending", "lp"]:
            current_pct = current.get(strategy, 0)
            target_pct = target_allocation.get(strategy, 0)
            diff = target_pct - current_pct
            
            if diff > 0:
                moves[strategy] = {"action": "increase", "amount": diff}
            elif diff < 0:
                moves[strategy] = {"action": "decrease", "amount": abs(diff)}
        
        # Estimate gas cost
        num_operations = len([m for m in moves.values() if m["amount"] > 0.01])
        estimated_gas = 200000 * num_operations  # Wei
        
        return {
            "current_allocation": current,
            "target_allocation": target_allocation,
            "moves": moves,
            "estimated_gas_wei": estimated_gas,
            "timestamp": datetime.now().isoformat()
        }
    
    def execute_rebalance(self, target_allocation: Dict[str, float]) -> Dict:
        """Execute rebalancing"""
        should_rebalance, reason = self.should_rebalance(target_allocation)
        
        if not should_rebalance:
            return {"success": False, "reason": reason}
        
        # Plan rebalance
        plan = self.plan_rebalance(target_allocation)
        
        logger.info(f"Executing rebalance: {plan}")
        
        # In production, this would call smart contracts
        # For now, just update state
        self.current_allocation = target_allocation.copy()
        self.last_rebalance = datetime.now()
        
        # Record in history
        self.optimization_history.append({
            "type": "rebalance",
            "from": plan["current_allocation"],
            "to": target_allocation,
            "timestamp": datetime.now().isoformat()
        })
        
        return {
            "success": True,
            "plan": plan,
            "new_allocation": self.current_allocation
        }
    
    # ========================================================================
    # PERFORMANCE TRACKING
    # ========================================================================
    
    def calculate_current_yield(self, total_value: float, apy_data: Dict[str, float]) -> float:
        """Calculate current yield for portfolio"""
        staking_yield = (
            total_value * self.current_allocation.get("staking", 0) * 
            (apy_data.get("staking", 3.5) / 100)
        )
        lending_yield = (
            total_value * self.current_allocation.get("lending", 0) * 
            (apy_data.get("lending", 2.0) / 100)
        )
        lp_yield = (
            total_value * self.current_allocation.get("lp", 0) * 
            (apy_data.get("lp", 4.0) / 100)
        )
        
        total_yield = staking_yield + lending_yield + lp_yield
        avg_apy = (total_yield / total_value) * 100 if total_value > 0 else 0
        
        return avg_apy
    
    def track_performance(self, total_value: float = 100) -> Dict:
        """Track optimization performance"""
        apy_data = self.get_apy_data()
        current_apy = self.calculate_current_yield(total_value, apy_data)
        
        return {
            "total_value": total_value,
            "current_allocation": self.current_allocation,
            "apy_breakdown": {
                "staking_apy": apy_data.get("staking", 3.5),
                "lending_apy": apy_data.get("lending", 2.0),
                "lp_apy": apy_data.get("lp", 4.0)
            },
            "portfolio_apy": current_apy,
            "default_apy": self._calculate_default_apy(apy_data),
            "optimization_delta": current_apy - self._calculate_default_apy(apy_data),
            "num_optimizations": len(self.optimization_history),
            "timestamp": datetime.now().isoformat()
        }
    
    def _calculate_default_apy(self, apy_data: Dict[str, float]) -> float:
        """Calculate APY with default allocation"""
        default = DEFAULT_ALLOCATION
        return (
            default["staking"] * apy_data.get("staking", 3.5) +
            default["lending"] * apy_data.get("lending", 2.0) +
            default["lp"] * apy_data.get("lp", 4.0)
        )
    
    # ========================================================================
    # OPTIMIZATION CYCLE
    # ========================================================================
    
    def run_optimization_cycle(self) -> Dict:
        """Run complete optimization cycle"""
        logger.info("Starting optimization cycle...")
        
        try:
            # Fetch market data
            market_data = self.fetch_market_data()
            
            # Detect risks
            risks = self.detect_risks(market_data)
            
            # Get recommended action
            action, reasoning = self.risk_scorer.recommend_action(
                risks["portfolio_risk"]
            )
            
            logger.info(f"Action: {action} - {reasoning}")
            
            # Calculate optimal allocation
            if action == "EMERGENCY_REBALANCE":
                strategy = "conservative"
            elif action in ["URGENT_REBALANCE", "DELEVERAGE"]:
                strategy = "conservative"
            elif action in ["REDUCE_RISK"]:
                strategy = "balanced"
            elif action in ["OPTIMIZE"]:
                strategy = "aggressive"
            else:
                strategy = "balanced"
            
            target_allocation = self.calculate_optimal_allocation(
                market_data=market_data,
                strategy=strategy
            )
            
            # Plan rebalance
            plan = self.plan_rebalance(target_allocation)
            
            # Execute if needed
            should_rebalance, rebalance_reason = self.should_rebalance(target_allocation)
            
            if should_rebalance:
                result = self.execute_rebalance(target_allocation)
                logger.info(f"Rebalance result: {result}")
            else:
                logger.info(f"No rebalance needed: {rebalance_reason}")
                result = {"success": False, "reason": rebalance_reason}
            
            # Track performance
            performance = self.track_performance()
            
            return {
                "cycle_completed": True,
                "market_data": market_data,
                "risks": risks,
                "recommended_action": action,
                "target_allocation": target_allocation,
                "rebalance_plan": plan,
                "rebalance_result": result,
                "performance": performance,
                "timestamp": datetime.now().isoformat()
            }
        
        except Exception as e:
            logger.error(f"Error in optimization cycle: {e}")
            return {
                "cycle_completed": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def publish_allocation(self, allocation: Dict, risk_score: float) -> bool:
        """Send allocation to backend/blockchain"""
        try:
            # In production, this sends to:
            # 1. Backend API via HTTP POST
            # 2. Smart contracts via Web3
            # 3. Message queue (Redis/RabbitMQ)
            logger.info(f"📤 Publishing allocation: {allocation}, risk_score: {risk_score}")
            return True
        except Exception as e:
            logger.error(f"Error publishing allocation: {e}")
            return False
