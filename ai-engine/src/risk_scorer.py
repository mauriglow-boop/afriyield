"""
Risk Scorer - Evaluates yield allocation risks and liquidation risk
"""

import logging
from typing import Dict, Tuple, Optional
from datetime import datetime
import math

logger = logging.getLogger(__name__)


class RiskScorer:
    """Evaluates allocation and market risks"""
    
    def __init__(self, constraints: Dict = None):
        """Initialize risk scorer with constraints"""
        self.constraints = constraints or {
            "max_staking": 0.80,
            "max_lending": 0.50,
            "max_lp": 0.30,
            "min_health_factor": 1.5,
            "max_single_position": 0.40
        }
        self.risk_history = []
    
    def validate_allocation(
        self,
        staking: float,
        lending: float,
        lp: float
    ) -> Tuple[bool, str, float]:
        """
        Validate allocation against constraints
        
        Returns:
            (is_valid, reason, risk_score)
        """
        # Check allocation sums to ~100%
        total = staking + lending + lp
        if abs(total - 1.0) > 0.02:
            return False, f"Allocation doesn't sum to 100% (got {total*100:.1f}%)", 1.0
        
        # Check individual limits
        if staking > self.constraints["max_staking"]:
            return False, f"Staking {staking*100:.0f}% exceeds max {self.constraints['max_staking']*100:.0f}%", 0.9
        
        if lending > self.constraints["max_lending"]:
            return False, f"Lending {lending*100:.0f}% exceeds max {self.constraints['max_lending']*100:.0f}%", 0.8
        
        if lp > self.constraints["max_lp"]:
            return False, f"LP {lp*100:.0f}% exceeds max {self.constraints['max_lp']*100:.0f}%", 0.85
        
        # Check single position
        if max(staking, lending, lp) > self.constraints["max_single_position"]:
            return False, f"Single position exceeds {self.constraints['max_single_position']*100:.0f}%", 0.75
        
        # Calculate risk score
        risk_score = self._calculate_allocation_risk(staking, lending, lp)
        
        return True, "Allocation valid", risk_score
    
    def _calculate_allocation_risk(
        self,
        staking: float,
        lending: float,
        lp: float
    ) -> float:
        """
        Calculate allocation risk score (0-1)
        
        Lower score = less risky
        - Concentrated allocations = higher risk
        - Unbalanced allocations = higher risk
        - Extreme allocations = higher risk
        """
        # Concentration risk
        concentrations = [staking, lending, lp]
        max_concentration = max(concentrations)
        concentration_risk = (max_concentration - 0.33) / 0.67  # 0.33 is balanced
        concentration_risk = max(0, min(1, concentration_risk))
        
        # Imbalance risk
        variance = sum((c - 0.33) ** 2 for c in concentrations) / 3
        imbalance_risk = min(1, variance * 3)
        
        # Lending risk (lending is riskier)
        lending_risk = lending * 0.3  # Lending adds 30% risk per 1.0 allocation
        
        # LP risk (LP is volatile)
        lp_risk = lp * 0.4  # LP adds 40% risk per 1.0 allocation
        
        # Weighted average
        risk_score = (
            concentration_risk * 0.3 +
            imbalance_risk * 0.2 +
            lending_risk * 0.25 +
            lp_risk * 0.25
        )
        
        return min(1.0, risk_score)
    
    def check_liquidation_risk(
        self,
        health_factor: float,
        liquidation_threshold: float = 1.5
    ) -> Tuple[str, float]:
        """
        Check liquidation risk based on health factor
        
        Returns:
            (risk_level, risk_score)
        """
        if health_factor < 1.0:
            return "LIQUIDATION_IMMINENT", 1.0
        elif health_factor < liquidation_threshold:
            return "CRITICAL", 0.8
        elif health_factor < liquidation_threshold * 1.3:
            return "WARNING", 0.6
        elif health_factor < liquidation_threshold * 1.6:
            return "ELEVATED", 0.4
        else:
            return "SAFE", 0.1
    
    def assess_market_risk(
        self,
        volatility: float,
        gas_price: float,
        trend: str = "neutral"
    ) -> Dict:
        """
        Assess overall market conditions
        
        Args:
            volatility: 30-day volatility (%)
            gas_price: Current gas price (Gwei)
            trend: market trend (bullish/neutral/bearish)
        """
        # Volatility risk
        if volatility > 50:
            vol_risk = "EXTREME"
            vol_score = 0.9
        elif volatility > 40:
            vol_risk = "HIGH"
            vol_score = 0.7
        elif volatility > 30:
            vol_risk = "ELEVATED"
            vol_score = 0.5
        elif volatility > 20:
            vol_risk = "MODERATE"
            vol_score = 0.3
        else:
            vol_risk = "LOW"
            vol_score = 0.1
        
        # Gas price impact
        if gas_price > 200:
            gas_risk = "EXPENSIVE"
            gas_score = 0.6
        elif gas_price > 100:
            gas_risk = "ELEVATED"
            gas_score = 0.4
        elif gas_price > 50:
            gas_risk = "MODERATE"
            gas_score = 0.2
        else:
            gas_risk = "LOW"
            gas_score = 0.1
        
        # Market trend risk
        trend_scores = {
            "bullish": {"risk": "LOW", "score": 0.2},
            "neutral": {"risk": "MODERATE", "score": 0.5},
            "bearish": {"risk": "HIGH", "score": 0.8}
        }
        trend_risk, trend_score = trend_scores.get(trend.lower(), {"risk": "MODERATE", "score": 0.5}).values()
        
        # Overall market risk
        overall_score = (vol_score * 0.4 + gas_score * 0.3 + trend_score * 0.3)
        
        return {
            "volatility": {
                "level": vol_risk,
                "value": volatility,
                "score": vol_score
            },
            "gas_price": {
                "level": gas_risk,
                "value": gas_price,
                "score": gas_score
            },
            "market_trend": {
                "trend": trend,
                "level": trend_risk,
                "score": trend_score
            },
            "overall_score": overall_score,
            "timestamp": datetime.now().isoformat()
        }
    
    def score_strategy_risk(
        self,
        strategy_name: str,
        yield_rate: float,
        tvl: float,
        days_active: int,
        audit_status: str = "unknown"
    ) -> Dict:
        """
        Score individual strategy risk
        
        Args:
            strategy_name: Name of strategy
            yield_rate: APY percentage
            tvl: Total value locked in strategy
            days_active: Days strategy has been active
            audit_status: "audited", "unaudited", "unknown"
        """
        risk_score = 0.0
        risk_factors = []
        
        # Yield rate risk (higher yields = higher risk)
        if yield_rate > 100:
            risk_score += 0.4
            risk_factors.append(f"Extreme yield {yield_rate:.0f}%")
        elif yield_rate > 50:
            risk_score += 0.3
            risk_factors.append(f"High yield {yield_rate:.0f}%")
        elif yield_rate > 20:
            risk_score += 0.15
            risk_factors.append(f"Moderate-high yield {yield_rate:.0f}%")
        
        # TVL risk (lower TVL = higher risk)
        if tvl < 10_000_000:  # < $10M
            risk_score += 0.3
            risk_factors.append(f"Low TVL ${tvl/1e6:.1f}M")
        elif tvl < 100_000_000:  # < $100M
            risk_score += 0.15
            risk_factors.append(f"Moderate TVL ${tvl/1e6:.1f}M")
        
        # Maturity risk (newer = higher risk)
        if days_active < 90:
            risk_score += 0.25
            risk_factors.append(f"New strategy ({days_active} days)")
        elif days_active < 365:
            risk_score += 0.1
            risk_factors.append(f"Relatively new ({days_active} days)")
        
        # Audit status risk
        if audit_status == "unaudited":
            risk_score += 0.2
            risk_factors.append("Not audited")
        elif audit_status == "unknown":
            risk_score += 0.1
            risk_factors.append("Audit status unknown")
        
        risk_score = min(1.0, risk_score)
        
        return {
            "strategy": strategy_name,
            "risk_score": risk_score,
            "risk_level": self._risk_level_from_score(risk_score),
            "risk_factors": risk_factors,
            "metrics": {
                "yield_rate": yield_rate,
                "tvl": tvl,
                "days_active": days_active,
                "audit_status": audit_status
            },
            "timestamp": datetime.now().isoformat()
        }
    
    def _risk_level_from_score(self, score: float) -> str:
        """Convert risk score to risk level"""
        if score < 0.15:
            return "VERY_LOW"
        elif score < 0.30:
            return "LOW"
        elif score < 0.50:
            return "MODERATE"
        elif score < 0.70:
            return "HIGH"
        else:
            return "VERY_HIGH"
    
    def calculate_portfolio_risk(
        self,
        allocation: Dict[str, float],
        market_conditions: Dict,
        strategy_risks: Dict[str, float],
        health_factor: float
    ) -> Dict:
        """
        Calculate overall portfolio risk
        
        Args:
            allocation: Current allocation {staking, lending, lp}
            market_conditions: Market risk assessment
            strategy_risks: Risk scores for each strategy
            health_factor: Current liquidation health factor
        """
        # Allocation risk
        is_valid, reason, allocation_risk = self.validate_allocation(
            allocation.get("staking", 0),
            allocation.get("lending", 0),
            allocation.get("lp", 0)
        )
        
        # Market risk
        market_risk = market_conditions.get("overall_score", 0.5)
        
        # Strategy risk (average across strategies)
        strategy_risk = sum(strategy_risks.values()) / len(strategy_risks) if strategy_risks else 0.5
        
        # Liquidation risk
        liquidation_level, liquidation_risk = self.check_liquidation_risk(health_factor)
        
        # Weighted portfolio risk
        portfolio_risk = (
            allocation_risk * 0.25 +
            market_risk * 0.25 +
            strategy_risk * 0.30 +
            liquidation_risk * 0.20
        )
        
        portfolio_risk = min(1.0, portfolio_risk)
        
        return {
            "portfolio_risk": portfolio_risk,
            "risk_level": self._risk_level_from_score(portfolio_risk),
            "risk_breakdown": {
                "allocation": allocation_risk,
                "market": market_risk,
                "strategy": strategy_risk,
                "liquidation": liquidation_risk
            },
            "allocation_valid": is_valid,
            "allocation_reason": reason,
            "liquidation_status": liquidation_level,
            "timestamp": datetime.now().isoformat()
        }
    
    def recommend_action(self, portfolio_risk: Dict) -> Tuple[str, str]:
        """
        Recommend action based on portfolio risk
        
        Returns:
            (action, reasoning)
        """
        risk_score = portfolio_risk.get("portfolio_risk", 0.5)
        risk_level = portfolio_risk.get("risk_level", "MODERATE")
        liquidation_status = portfolio_risk.get("liquidation_status", "SAFE")
        
        # Emergency actions
        if liquidation_status == "LIQUIDATION_IMMINENT":
            return "EMERGENCY_REBALANCE", "Liquidation risk imminent - rebalance to safe assets immediately"
        
        if liquidation_status == "CRITICAL":
            return "URGENT_REBALANCE", "Critical liquidation risk - reduce leverage urgently"
        
        # Risk-based actions
        if risk_level == "VERY_HIGH":
            return "DELEVERAGE", "Portfolio risk very high - move to conservative allocation"
        
        if risk_level == "HIGH":
            return "REDUCE_RISK", "Portfolio risk high - consider reducing leveraged positions"
        
        if risk_level == "MODERATE":
            if risk_score > 0.55:
                return "MONITOR", "Portfolio risk elevated - monitor positions closely"
            else:
                return "MAINTAIN", "Portfolio risk manageable - maintain current allocation"
        
        if risk_level in ["LOW", "VERY_LOW"]:
            return "OPTIMIZE", "Portfolio risk low - consider yield optimization"
        
        return "MAINTAIN", "No significant risk detected"
