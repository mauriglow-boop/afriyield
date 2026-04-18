"""
Tests for YieldOptimizer
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.optimizer import YieldOptimizer
from src.risk_scorer import RiskScorer
from src.config import DEFAULT_ALLOCATION, CONSTRAINTS


class TestYieldOptimizer:
    """Test suite for YieldOptimizer"""
    
    @pytest.fixture
    def optimizer(self):
        """Create optimizer instance"""
        return YieldOptimizer()
    
    def test_initialization(self, optimizer):
        """Test optimizer initialization"""
        assert optimizer.current_allocation == DEFAULT_ALLOCATION
        assert optimizer.optimization_history == []
        assert optimizer.last_rebalance is None
    
    def test_calculate_allocation_v1_rules_default(self, optimizer):
        """Test rule-based allocation with default APYs"""
        apy_data = {
            "staking": 3.5,
            "lending": 2.0,
            "lp": 4.0
        }
        
        allocation = optimizer.calculate_allocation_v1_rules(apy_data)
        
        # Should be close to default allocation
        assert abs(allocation["staking"] - DEFAULT_ALLOCATION["staking"]) < 0.1
        assert abs(allocation["lending"] - DEFAULT_ALLOCATION["lending"]) < 0.1
        assert abs(allocation["lp"] - DEFAULT_ALLOCATION["lp"]) < 0.1
        
        # Should sum to 1.0
        assert abs(sum(allocation.values()) - 1.0) < 0.01
    
    def test_calculate_allocation_v1_lending_higher(self, optimizer):
        """Test allocation when lending APY is higher"""
        apy_data = {
            "staking": 3.5,
            "lending": 5.0,
            "lp": 4.0
        }
        
        allocation = optimizer.calculate_allocation_v1_rules(apy_data)
        
        # Should allocate more to lending
        assert allocation["lending"] > DEFAULT_ALLOCATION["lending"]
        assert allocation["staking"] < DEFAULT_ALLOCATION["staking"]
        assert sum(allocation.values()) == pytest.approx(1.0, abs=0.01)
    
    def test_validate_allocation_valid(self, optimizer):
        """Test validation of valid allocation"""
        is_valid, reason, risk = optimizer.risk_scorer.validate_allocation(0.6, 0.3, 0.1)
        
        assert is_valid
        assert reason == "Allocation valid"
        assert 0 <= risk <= 1
    
    def test_validate_allocation_exceeds_staking_limit(self, optimizer):
        """Test validation when staking exceeds limit"""
        is_valid, reason, risk = optimizer.risk_scorer.validate_allocation(0.85, 0.1, 0.05)
        
        assert not is_valid
        assert "Staking" in reason
    
    def test_validate_allocation_exceeds_lending_limit(self, optimizer):
        """Test validation when lending exceeds limit"""
        is_valid, reason, risk = optimizer.risk_scorer.validate_allocation(0.3, 0.6, 0.1)
        
        assert not is_valid
        assert "Lending" in reason
    
    def test_validate_allocation_exceeds_lp_limit(self, optimizer):
        """Test validation when LP exceeds limit"""
        is_valid, reason, risk = optimizer.risk_scorer.validate_allocation(0.4, 0.3, 0.35)
        
        assert not is_valid
        assert "LP" in reason
    
    def test_should_not_rebalance_insufficient_change(self, optimizer):
        """Test that rebalancing doesn't happen with small changes"""
        target = {
            "staking": 0.61,  # Only 1% change
            "lending": 0.29,
            "lp": 0.10
        }
        
        should_rebalance, reason = optimizer.should_rebalance(target)
        
        assert not should_rebalance
        assert "below threshold" in reason.lower()
    
    def test_should_rebalance_significant_change(self, optimizer):
        """Test that rebalancing happens with significant changes"""
        target = {
            "staking": 0.50,  # 10% change
            "lending": 0.35,
            "lp": 0.15
        }
        
        should_rebalance, reason = optimizer.should_rebalance(target)
        
        assert should_rebalance
        assert "rebalance needed" in reason.lower()
    
    def test_plan_rebalance(self, optimizer):
        """Test rebalance planning"""
        target = {
            "staking": 0.50,
            "lending": 0.35,
            "lp": 0.15
        }
        
        plan = optimizer.plan_rebalance(target)
        
        assert "current_allocation" in plan
        assert "target_allocation" in plan
        assert "moves" in plan
        assert "estimated_gas_wei" in plan
        
        # Check moves
        moves = plan["moves"]
        if abs(target["staking"] - DEFAULT_ALLOCATION["staking"]) > 0.01:
            assert "staking" in moves
    
    def test_execute_rebalance(self, optimizer):
        """Test rebalance execution"""
        # Set significant target
        target = {
            "staking": 0.50,
            "lending": 0.35,
            "lp": 0.15
        }
        
        result = optimizer.execute_rebalance(target)
        
        assert result["success"]
        assert optimizer.current_allocation == target
        assert optimizer.last_rebalance is not None
        assert len(optimizer.optimization_history) > 0
    
    def test_calculate_current_yield(self, optimizer):
        """Test yield calculation"""
        apy_data = {
            "staking": 4.0,
            "lending": 2.0,
            "lp": 5.0
        }
        
        total_value = 100_000
        yield_apy = optimizer.calculate_current_yield(total_value, apy_data)
        
        # Should be weighted average
        expected = (0.6 * 4.0 + 0.3 * 2.0 + 0.1 * 5.0)
        assert abs(yield_apy - expected) < 0.1
    
    def test_track_performance(self, optimizer):
        """Test performance tracking"""
        performance = optimizer.track_performance(total_value=100_000)
        
        assert "total_value" in performance
        assert "current_allocation" in performance
        assert "apy_breakdown" in performance
        assert "portfolio_apy" in performance
        assert "optimization_delta" in performance
    
    def test_detect_risks(self, optimizer):
        """Test risk detection"""
        market_data = {
            "volatility": {"volatility_30d": 0.35},
            "gas_price": {"standard_gas_gwei": 50},
            "eth_price": {"change_24h": 1.0}
        }
        optimizer.current_market_data = market_data
        
        risks = optimizer.detect_risks(market_data)
        
        assert "market_conditions" in risks
        assert "allocation" in risks
        assert "liquidation" in risks
        assert "portfolio_risk" in risks
    
    def test_optimization_cycle_basic(self, optimizer):
        """Test complete optimization cycle"""
        # Mock the data fetcher
        with patch.object(optimizer.data_fetcher, 'fetch_all_market_data') as mock_fetch:
            mock_fetch.return_value = {
                "eth_price": {"price": 2500, "change_24h": 1.0},
                "staking_apy": {"lido_apy": 3.5},
                "lending_apy": {"aave": {"eth_apy": 2.0}, "compound": {"eth_apy": 1.8}},
                "lp_apy": {"uniswap": {"eth_usdc_apy": 4.5}, "curve": {"curve_apy": 3.5}},
                "volatility": {"volatility_30d": 0.35},
                "gas_price": {"standard_gas_gwei": 50}
            }
            
            result = optimizer.run_optimization_cycle()
            
            assert result["cycle_completed"]
            assert "market_data" in result
            assert "risks" in result
            assert "recommended_action" in result
            assert "target_allocation" in result
            assert "performance" in result


class TestAllocationConstraints:
    """Test allocation constraint validation"""
    
    def test_constraints_sum_to_100_percent(self):
        """Verify default allocation is 100%"""
        total = sum(DEFAULT_ALLOCATION.values())
        assert total == pytest.approx(1.0, abs=0.01)
    
    def test_constraints_within_limits(self):
        """Verify all constraints are reasonable"""
        assert DEFAULT_ALLOCATION["staking"] <= CONSTRAINTS["max_staking"]
        assert DEFAULT_ALLOCATION["lending"] <= CONSTRAINTS["max_lending"]
        assert DEFAULT_ALLOCATION["lp"] <= CONSTRAINTS["max_lp"]


class TestAPYCalculations:
    """Test APY and yield calculations"""
    
    def test_blended_apy_calculation(self):
        """Test blended APY calculation"""
        optimizer = YieldOptimizer()
        
        apy_data = {
            "staking": 3.0,
            "lending": 5.0,
            "lp": 7.0
        }
        
        # With default allocation
        blended_apy = optimizer.calculate_current_yield(100_000, apy_data)
        expected = 0.6 * 3.0 + 0.3 * 5.0 + 0.1 * 7.0
        
        assert blended_apy == pytest.approx(expected)
    
    def test_yield_scales_with_tvl(self):
        """Test that yield scales properly with TVL"""
        optimizer = YieldOptimizer()
        
        apy_data = {
            "staking": 4.0,
            "lending": 2.0,
            "lp": 5.0
        }
        
        yield_100k = optimizer.calculate_current_yield(100_000, apy_data)
        yield_1m = optimizer.calculate_current_yield(1_000_000, apy_data)
        
        # APY should be the same regardless of scale
        assert abs(yield_100k - yield_1m) < 0.1
