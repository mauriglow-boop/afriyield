"""
Tests for RiskScorer
"""

import pytest
from src.risk_scorer import RiskScorer
from src.config import CONSTRAINTS


class TestRiskScorer:
    """Test suite for RiskScorer"""
    
    @pytest.fixture
    def risk_scorer(self):
        """Create risk scorer instance"""
        return RiskScorer(CONSTRAINTS)
    
    def test_initialization(self, risk_scorer):
        """Test risk scorer initialization"""
        assert risk_scorer.constraints == CONSTRAINTS
        assert risk_scorer.risk_history == []
    
    def test_validate_allocation_valid(self, risk_scorer):
        """Test validation of valid allocation"""
        is_valid, reason, risk = risk_scorer.validate_allocation(0.6, 0.3, 0.1)
        
        assert is_valid
        assert reason == "Allocation valid"
        assert 0 <= risk <= 1
    
    def test_validate_allocation_exceeds_staking(self, risk_scorer):
        """Test validation fails when staking exceeds limit"""
        is_valid, reason, risk = risk_scorer.validate_allocation(0.85, 0.1, 0.05)
        
        assert not is_valid
        assert "Staking" in reason
    
    def test_validate_allocation_exceeds_lending(self, risk_scorer):
        """Test validation fails when lending exceeds limit"""
        is_valid, reason, risk = risk_scorer.validate_allocation(0.3, 0.6, 0.1)
        
        assert not is_valid
        assert "Lending" in reason
    
    def test_validate_allocation_exceeds_lp(self, risk_scorer):
        """Test validation fails when LP exceeds limit"""
        is_valid, reason, risk = risk_scorer.validate_allocation(0.4, 0.3, 0.35)
        
        assert not is_valid
        assert "LP" in reason
    
    def test_validate_allocation_doesnt_sum_to_100(self, risk_scorer):
        """Test validation fails when allocation doesn't sum to 100%"""
        is_valid, reason, risk = risk_scorer.validate_allocation(0.5, 0.3, 0.1)
        
        assert not is_valid
        assert "doesn't sum to 100%" in reason
    
    def test_validate_allocation_concentrated(self, risk_scorer):
        """Test validation fails with too much concentration"""
        is_valid, reason, risk = risk_scorer.validate_allocation(0.45, 0.3, 0.25)
        
        assert not is_valid
        assert "Single position" in reason
    
    def test_liquidation_risk_safe(self, risk_scorer):
        """Test liquidation risk assessment - safe"""
        level, score = risk_scorer.check_liquidation_risk(3.0)
        
        assert level == "SAFE"
        assert score == 0.1
    
    def test_liquidation_risk_elevated(self, risk_scorer):
        """Test liquidation risk assessment - elevated"""
        level, score = risk_scorer.check_liquidation_risk(2.0)
        
        assert level == "ELEVATED"
        assert 0.3 <= score <= 0.5
    
    def test_liquidation_risk_warning(self, risk_scorer):
        """Test liquidation risk assessment - warning"""
        level, score = risk_scorer.check_liquidation_risk(1.7)
        
        assert level == "WARNING"
        assert 0.5 <= score <= 0.7
    
    def test_liquidation_risk_critical(self, risk_scorer):
        """Test liquidation risk assessment - critical"""
        level, score = risk_scorer.check_liquidation_risk(1.2)
        
        assert level == "CRITICAL"
        assert score >= 0.7
    
    def test_liquidation_risk_imminent(self, risk_scorer):
        """Test liquidation risk assessment - imminent"""
        level, score = risk_scorer.check_liquidation_risk(0.5)
        
        assert level == "LIQUIDATION_IMMINENT"
        assert score >= 0.9
    
    def test_market_risk_low_volatility(self, risk_scorer):
        """Test market risk with low volatility"""
        result = risk_scorer.assess_market_risk(
            volatility=15,
            gas_price=30,
            trend="bullish"
        )
        
        assert result["volatility"]["level"] == "LOW"
        assert result["gas_price"]["level"] == "LOW"
        assert result["market_trend"]["level"] == "LOW"
        assert result["overall_score"] < 0.3
    
    def test_market_risk_high_volatility(self, risk_scorer):
        """Test market risk with high volatility"""
        result = risk_scorer.assess_market_risk(
            volatility=50,
            gas_price=200,
            trend="bearish"
        )
        
        assert result["volatility"]["level"] == "EXTREME"
        assert result["gas_price"]["level"] == "EXPENSIVE"
        assert result["market_trend"]["level"] == "HIGH"
        assert result["overall_score"] > 0.7
    
    def test_strategy_risk_low_apy(self, risk_scorer):
        """Test strategy risk assessment - low APY"""
        result = risk_scorer.score_strategy_risk(
            strategy_name="staking",
            yield_rate=3.5,
            tvl=50_000_000_000,
            days_active=730,
            audit_status="audited"
        )
        
        assert result["risk_level"] in ["LOW", "VERY_LOW"]
        assert result["risk_score"] < 0.3
    
    def test_strategy_risk_high_apy(self, risk_scorer):
        """Test strategy risk assessment - high APY"""
        result = risk_scorer.score_strategy_risk(
            strategy_name="yield_farm",
            yield_rate=150,
            tvl=5_000_000,
            days_active=30,
            audit_status="unaudited"
        )
        
        assert result["risk_level"] in ["HIGH", "VERY_HIGH"]
        assert result["risk_score"] > 0.5
    
    def test_portfolio_risk_conservative(self, risk_scorer):
        """Test portfolio risk calculation - conservative"""
        allocation = {"staking": 0.7, "lending": 0.2, "lp": 0.1}
        market = {"volatility": {"score": 0.2}, "overall_score": 0.2}
        strategies = {"staking": 0.1, "lending": 0.3}
        
        result = risk_scorer.calculate_portfolio_risk(
            allocation=allocation,
            market_conditions=market,
            strategy_risks=strategies,
            health_factor=3.0
        )
        
        assert result["risk_level"] in ["VERY_LOW", "LOW"]
        assert result["portfolio_risk"] < 0.4
    
    def test_portfolio_risk_aggressive(self, risk_scorer):
        """Test portfolio risk calculation - aggressive"""
        allocation = {"staking": 0.2, "lending": 0.5, "lp": 0.3}
        market = {"volatility": {"score": 0.8}, "overall_score": 0.8}
        strategies = {"staking": 0.1, "lending": 0.6, "lp": 0.7}
        
        result = risk_scorer.calculate_portfolio_risk(
            allocation=allocation,
            market_conditions=market,
            strategy_risks=strategies,
            health_factor=1.6
        )
        
        assert result["risk_level"] in ["HIGH", "VERY_HIGH"]
        assert result["portfolio_risk"] > 0.6
    
    def test_recommend_action_emergency(self, risk_scorer):
        """Test action recommendation - emergency"""
        portfolio_risk = {
            "portfolio_risk": 0.95,
            "risk_level": "VERY_HIGH",
            "liquidation_status": "LIQUIDATION_IMMINENT"
        }
        
        action, reasoning = risk_scorer.recommend_action(portfolio_risk)
        
        assert action == "EMERGENCY_REBALANCE"
    
    def test_recommend_action_urgent(self, risk_scorer):
        """Test action recommendation - urgent"""
        portfolio_risk = {
            "portfolio_risk": 0.8,
            "risk_level": "HIGH",
            "liquidation_status": "CRITICAL"
        }
        
        action, reasoning = risk_scorer.recommend_action(portfolio_risk)
        
        assert action == "URGENT_REBALANCE"
    
    def test_recommend_action_optimize(self, risk_scorer):
        """Test action recommendation - optimize"""
        portfolio_risk = {
            "portfolio_risk": 0.1,
            "risk_level": "VERY_LOW",
            "liquidation_status": "SAFE"
        }
        
        action, reasoning = risk_scorer.recommend_action(portfolio_risk)
        
        assert action == "OPTIMIZE"
    
    def test_allocation_risk_concentration(self, risk_scorer):
        """Test that concentrated allocations have higher risk"""
        concentrated = risk_scorer._calculate_allocation_risk(0.8, 0.1, 0.1)
        balanced = risk_scorer._calculate_allocation_risk(0.33, 0.33, 0.34)
        
        assert concentrated > balanced
    
    def test_allocation_risk_imbalance(self, risk_scorer):
        """Test that imbalanced allocations have higher risk"""
        imbalanced = risk_scorer._calculate_allocation_risk(0.5, 0.3, 0.2)
        balanced = risk_scorer._calculate_allocation_risk(0.33, 0.33, 0.34)
        
        assert imbalanced > balanced


class TestRiskLevelClassification:
    """Test risk level classifications"""
    
    @pytest.fixture
    def risk_scorer(self):
        return RiskScorer()
    
    def test_risk_score_to_level_very_low(self, risk_scorer):
        """Test classification of very low risk"""
        level = risk_scorer._risk_level_from_score(0.05)
        assert level == "VERY_LOW"
    
    def test_risk_score_to_level_low(self, risk_scorer):
        """Test classification of low risk"""
        level = risk_scorer._risk_level_from_score(0.20)
        assert level == "LOW"
    
    def test_risk_score_to_level_moderate(self, risk_scorer):
        """Test classification of moderate risk"""
        level = risk_scorer._risk_level_from_score(0.40)
        assert level == "MODERATE"
    
    def test_risk_score_to_level_high(self, risk_scorer):
        """Test classification of high risk"""
        level = risk_scorer._risk_level_from_score(0.60)
        assert level == "HIGH"
    
    def test_risk_score_to_level_very_high(self, risk_scorer):
        """Test classification of very high risk"""
        level = risk_scorer._risk_level_from_score(0.85)
        assert level == "VERY_HIGH"
