"""
AI Engine Integration Service
Bridges Django backend with autonomous AI yield optimizer
"""

import json
import logging
import requests
from typing import Dict, Optional, Tuple
from decimal import Decimal
from datetime import datetime, timedelta
from django.core.cache import cache
from django.conf import settings

logger = logging.getLogger(__name__)


class AIIntegrationService:
    """Service to communicate with and integrate AI engine"""
    
    def __init__(self):
        """Initialize AI integration"""
        self.ai_engine_url = getattr(settings, 'AI_ENGINE_URL', 'http://localhost:5000')
        self.cache_timeout = 300  # 5 minutes
        self.enable_auto_rebalance = getattr(settings, 'AI_AUTO_REBALANCE_ENABLED', True)
    
    # ========================================================================
    # MARKET DATA & OPTIMIZATION
    # ========================================================================
    
    def get_market_analysis(self) -> Dict:
        """Get current market analysis from AI engine"""
        cache_key = "ai_market_analysis"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        try:
            # Fetch market conditions
            result = {
                'timestamp': datetime.now().isoformat(),
                'eth_price': self._get_eth_price(),
                'market_volatility': self._get_market_volatility(),
                'apy_data': self._get_apy_data(),
                'market_condition': self._assess_market_condition(),
                'risk_level': self._assess_system_risk()
            }
            
            cache.set(cache_key, result, self.cache_timeout)
            logger.info(f"Market Analysis: Volatility {result['market_volatility']:.2f}%, Risk {result['risk_level']}")
            return result
            
        except Exception as e:
            logger.error(f"Error getting market analysis: {e}")
            return self._default_market_analysis()
    
    def get_optimization_recommendation(self, user_risk_profile: str = 'balanced') -> Dict:
        """Get allocation recommendation from AI optimizer"""
        cache_key = f"ai_optimization_{user_risk_profile}"
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        try:
            market_data = self.get_market_analysis()
            
            # Query AI engine for optimization
            recommendation = self._calculate_optimal_allocation(
                apy_data=market_data['apy_data'],
                market_volatility=market_data['market_volatility'],
                risk_profile=user_risk_profile
            )
            
            cache.set(cache_key, recommendation, self.cache_timeout)
            logger.info(f"Optimization Recommendation: {recommendation['action']}")
            return recommendation
            
        except Exception as e:
            logger.error(f"Error getting optimization: {e}")
            return self._default_recommendation(user_risk_profile)
    
    def get_rebalance_signal(self, current_allocation: Dict[str, float]) -> Tuple[bool, Dict]:
        """
        Determine if rebalancing is needed based on AI analysis
        Returns: (should_rebalance, recommendation)
        """
        try:
            recommendation = self.get_optimization_recommendation()
            target_allocation = recommendation['allocation']
            
            # Calculate deviation from target
            max_deviation = 0.05  # 5% threshold
            
            deviations = {
                'staking': abs(current_allocation.get('staking', 0) - target_allocation['staking']),
                'lending': abs(current_allocation.get('lending', 0) - target_allocation['lending']),
                'lp': abs(current_allocation.get('lp', 0) - target_allocation['lp'])
            }
            
            max_dev = max(deviations.values())
            should_rebalance = max_dev > max_deviation
            
            return should_rebalance, {
                'target_allocation': target_allocation,
                'current_allocation': current_allocation,
                'deviations': deviations,
                'max_deviation': max_dev,
                'reason': recommendation.get('reasoning', 'Market conditions changed'),
                'confidence': recommendation.get('confidence', 0.8)
            }
        
        except Exception as e:
            logger.error(f"Error getting rebalance signal: {e}")
            return False, {}
    
    def get_risk_assessment(self, portfolio_data: Dict) -> Dict:
        """Assess portfolio risk using AI risk scorer"""
        cache_key = "ai_risk_assessment"
        
        try:
            market_data = self.get_market_analysis()
            
            assessment = {
                'portfolio_risk_score': self._calculate_risk_score(portfolio_data, market_data),
                'liquidation_risk': self._assess_liquidation_risk(portfolio_data),
                'concentration_risk': self._assess_concentration_risk(portfolio_data),
                'market_condition_risk': market_data['risk_level'],
                'recommendations': self._get_risk_mitigation_actions(portfolio_data, market_data),
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info(f"Risk Assessment: {assessment['portfolio_risk_score']:.2f}")
            return assessment
            
        except Exception as e:
            logger.error(f"Error assessing risk: {e}")
            return self._default_risk_assessment()
    
    # ========================================================================
    # INTERNAL CALCULATION METHODS
    # ========================================================================
    
    def _get_eth_price(self) -> float:
        """Get current ETH price"""
        from app.services.analytics import AnalyticsService
        analytics = AnalyticsService()
        
        try:
            # Could fetch from CoinGecko, for now return mock
            return 2500.0  # Mock price
        except:
            return 2500.0
    
    def _get_market_volatility(self) -> float:
        """Calculate 30-day market volatility"""
        try:
            # 30-day volatility indicator
            # This would typically pull from historical price data
            return 0.25  # 25% mock volatility
        except:
            return 0.25
    
    def _get_apy_data(self) -> Dict[str, float]:
        """Get current APY across strategies"""
        from app.services.analytics import AnalyticsService
        analytics = AnalyticsService()
        
        try:
            return {
                'staking': float(analytics.get_protocol_apy('staking') or 3.5),
                'lending': float(analytics.get_protocol_apy('lending') or 2.0),
                'lp': float(analytics.get_protocol_apy('lp') or 4.0)
            }
        except:
            return {
                'staking': 3.5,
                'lending': 2.0,
                'lp': 4.0
            }
    
    def _assess_market_condition(self) -> str:
        """Assess market condition (bullish/neutral/bearish)"""
        volatility = self._get_market_volatility()
        
        if volatility > 0.40:
            return 'bearish'
        elif volatility > 0.30:
            return 'neutral'
        else:
            return 'bullish'
    
    def _assess_system_risk(self) -> float:
        """Return system-wide risk level (0-1)"""
        volatility = self._get_market_volatility()
        # Normalize: 0% volatility = 0 risk, 50% volatility = 1.0 risk
        return min(volatility / 0.50, 1.0)
    
    def _calculate_optimal_allocation(
        self, 
        apy_data: Dict[str, float],
        market_volatility: float,
        risk_profile: str
    ) -> Dict:
        """Calculate optimal allocation based on AI rules"""
        
        # Rule-based optimization (mirroring ai-engine logic)
        staking_apy = apy_data.get('staking', 3.5)
        lending_apy = apy_data.get('lending', 2.0)
        lp_apy = apy_data.get('lp', 4.0)
        
        # Start with profile defaults
        risk_profiles = {
            'conservative': {'staking': 0.70, 'lending': 0.20, 'lp': 0.10},
            'balanced': {'staking': 0.60, 'lending': 0.30, 'lp': 0.10},
            'aggressive': {'staking': 0.40, 'lending': 0.40, 'lp': 0.20}
        }
        
        allocation = risk_profiles.get(risk_profile, risk_profiles['balanced']).copy()
        
        # Adjust for high volatility (defensive mode)
        if market_volatility > 0.40:
            allocation['staking'] = min(allocation['staking'] + 0.10, 0.80)
            allocation['lending'] = max(allocation['lending'] - 0.05, 0.10)
            allocation['lp'] = max(allocation['lp'] - 0.05, 0.05)
        
        # Adjust for high lending APY
        if lending_apy > staking_apy + 1.0:
            allocation['lending'] = min(allocation['lending'] + 0.05, 0.50)
            allocation['staking'] = max(allocation['staking'] - 0.05, 0.40)
        
        return {
            'allocation': {
                'staking': round(allocation['staking'], 2),
                'lending': round(allocation['lending'], 2),
                'lp': round(allocation['lp'], 2)
            },
            'action': 'REBALANCE' if market_volatility > 0.35 else 'MONITOR',
            'reasoning': f'Market volatility {market_volatility:.1%}, Sys risk {min(market_volatility/0.5, 1):.1%}',
            'confidence': 1.0 - (market_volatility / 2.0),  # Lower confidence in volatile markets
            'apy_projection': {
                'staking': staking_apy,
                'lending': lending_apy,
                'lp': lp_apy
            }
        }
    
    def _calculate_risk_score(self, portfolio_data: Dict, market_data: Dict) -> float:
        """Calculate portfolio risk score (0-1)"""
        concentration_risk = self._assess_concentration_risk(portfolio_data)
        liquidation_risk = self._assess_liquidation_risk(portfolio_data)
        market_risk = market_data['risk_level']
        
        # Weighted average
        return (concentration_risk * 0.3 + liquidation_risk * 0.3 + market_risk * 0.4)
    
    def _assess_concentration_risk(self, portfolio_data: Dict) -> float:
        """Risk from over-concentration in single asset/protocol"""
        allocation = portfolio_data.get('allocation', {})
        values = list(allocation.values())
        
        if not values:
            return 0.0
        
        # Herfindahl index for concentration
        hhi = sum(v ** 2 for v in values)
        # Normalize: 1/n = no concentration, 1 = max concentration
        n = len(values)
        min_hhi = 1 / n
        concentration = (hhi - min_hhi) / (1 - min_hhi)
        
        return min(concentration, 1.0)
    
    def _assess_liquidation_risk(self, portfolio_data: Dict) -> float:
        """Risk of protocol liquidation"""
        protocols = portfolio_data.get('protocols', [])
        
        # Mock: all protocols have low liquidation risk
        return 0.1
    
    def _get_risk_mitigation_actions(self, portfolio_data: Dict, market_data: Dict) -> list:
        """Get recommended risk mitigation actions"""
        actions = []
        
        if market_data['risk_level'] > 0.7:
            actions.append({
                'action': 'INCREASE_STAKING',
                'description': 'High market risk: Move more capital to staking',
                'impact': 'RISK_REDUCTION'
            })
        
        concentration_risk = self._assess_concentration_risk(portfolio_data)
        if concentration_risk > 0.6:
            actions.append({
                'action': 'DIVERSIFY',
                'description': 'Portfolio is concentrated: Diversify across protocols',
                'impact': 'RISK_REDUCTION'
            })
        
        return actions
    
    # ========================================================================
    # DEFAULT FALLBACK VALUES
    # ========================================================================
    
    def _default_market_analysis(self) -> Dict:
        """Return default market analysis when AI unavailable"""
        return {
            'timestamp': datetime.now().isoformat(),
            'eth_price': 2500.0,
            'market_volatility': 0.25,
            'apy_data': {'staking': 3.5, 'lending': 2.0, 'lp': 4.0},
            'market_condition': 'neutral',
            'risk_level': 0.3,
            'status': 'fallback'
        }
    
    def _default_recommendation(self, risk_profile: str) -> Dict:
        """Return default recommendation when AI unavailable"""
        defaults = {
            'conservative': {'staking': 0.70, 'lending': 0.20, 'lp': 0.10},
            'balanced': {'staking': 0.60, 'lending': 0.30, 'lp': 0.10},
            'aggressive': {'staking': 0.40, 'lending': 0.40, 'lp': 0.20}
        }
        
        allocation = defaults.get(risk_profile, defaults['balanced'])
        
        return {
            'allocation': allocation,
            'action': 'MONITOR',
            'reasoning': 'Using default allocation (AI offline)',
            'confidence': 0.5,
            'status': 'fallback'
        }
    
    def _default_risk_assessment(self) -> Dict:
        """Return default risk assessment when AI unavailable"""
        return {
            'portfolio_risk_score': 0.3,
            'liquidation_risk': 0.1,
            'concentration_risk': 0.2,
            'market_condition_risk': 0.3,
            'recommendations': [],
            'status': 'fallback'
        }
