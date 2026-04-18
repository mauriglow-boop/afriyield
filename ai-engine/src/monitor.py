"""
Yield Monitor - Tracks performance, metrics, and alerts
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics

logger = logging.getLogger(__name__)


class YieldMonitor:
    """Monitor yield accumulation and portfolio performance"""
    
    def __init__(self, alert_thresholds: Optional[Dict] = None):
        """Initialize monitor"""
        self.performance_history: List[Dict] = []
        self.allocation_history: List[Dict] = []
        self.risk_history: List[Dict] = []
        self.rebalance_history: List[Dict] = []
        
        # Alert thresholds
        self.alert_thresholds = alert_thresholds or {
            "apy_drop": 0.5,          # APY drops >0.5%
            "volatility_spike": 0.15,  # Volatility increases >15%
            "health_factor_drop": 0.3, # Health factor drops >0.3x
            "tvl_drop": 0.10,         # TVL drops >10%
            "max_daily_variance": 0.2  # Daily APY varies >20% from avg
        }
    
    # ========================================================================
    # PERFORMANCE TRACKING
    # ========================================================================
    
    def track_performance(
        self,
        tvl: float,
        current_apy: float,
        allocation: Dict[str, float],
        strategy_breakdown: Optional[Dict] = None
    ) -> Dict:
        """Track current performance metrics"""
        
        performance = {
            "tvl": tvl,
            "apy": current_apy,
            "allocation": allocation,
            "strategy_breakdown": strategy_breakdown or {},
            "timestamp": datetime.now().isoformat()
        }
        
        self.performance_history.append(performance)
        
        # Check for alerts
        alerts = self._check_performance_alerts(performance)
        
        return {
            "performance": performance,
            "alerts": alerts
        }
    
    def _check_performance_alerts(self, current: Dict) -> List[Dict]:
        """Check for performance anomalies"""
        alerts = []
        
        if len(self.performance_history) < 2:
            return alerts
        
        previous = self.performance_history[-2]
        
        # APY drop alert
        apy_drop = previous["apy"] - current["apy"]
        if apy_drop > self.alert_thresholds["apy_drop"]:
            alerts.append({
                "type": "APY_DROP",
                "severity": "WARNING",
                "message": f"APY dropped from {previous['apy']:.2f}% to {current['apy']:.2f}%",
                "value": apy_drop
            })
        
        # TVL drop alert
        if previous["tvl"] > 0:
            tvl_drop_pct = (previous["tvl"] - current["tvl"]) / previous["tvl"]
            if tvl_drop_pct > self.alert_thresholds["tvl_drop"]:
                alerts.append({
                    "type": "TVL_DROP",
                    "severity": "WARNING",
                    "message": f"TVL dropped {tvl_drop_pct*100:.1f}%",
                    "value": tvl_drop_pct
                })
        
        return alerts
    
    def get_performance_metrics(self, period_days: int = 30) -> Dict:
        """Get aggregated performance metrics for period"""
        
        cutoff_time = datetime.now() - timedelta(days=period_days)
        relevant_history = [
            p for p in self.performance_history
            if datetime.fromisoformat(p["timestamp"]) > cutoff_time
        ]
        
        if not relevant_history:
            return {"error": "No data available"}
        
        apys = [p["apy"] for p in relevant_history]
        tvls = [p["tvl"] for p in relevant_history]
        
        return {
            "period_days": period_days,
            "data_points": len(relevant_history),
            "apy": {
                "current": apys[-1] if apys else 0,
                "average": statistics.mean(apys) if apys else 0,
                "max": max(apys) if apys else 0,
                "min": min(apys) if apys else 0,
                "stdev": statistics.stdev(apys) if len(apys) > 1 else 0
            },
            "tvl": {
                "current": tvls[-1] if tvls else 0,
                "average": statistics.mean(tvls) if tvls else 0,
                "max": max(tvls) if tvls else 0,
                "min": min(tvls) if tvls else 0,
                "total_change": tvls[-1] - tvls[0] if len(tvls) > 1 else 0
            },
            "timestamp": datetime.now().isoformat()
        }
    
    # ========================================================================
    # ALLOCATION TRACKING
    # ========================================================================
    
    def track_allocation_change(
        self,
        from_allocation: Dict[str, float],
        to_allocation: Dict[str, float],
        reason: str = "periodic_optimization"
    ) -> Dict:
        """Track allocation changes"""
        
        change_record = {
            "from": from_allocation,
            "to": to_allocation,
            "changes": {
                k: to_allocation.get(k, 0) - from_allocation.get(k, 0)
                for k in from_allocation.keys()
            },
            "reason": reason,
            "timestamp": datetime.now().isoformat()
        }
        
        self.allocation_history.append(change_record)
        return change_record
    
    def get_allocation_changes(self, limit: int = 10) -> List[Dict]:
        """Get recent allocation changes"""
        return self.allocation_history[-limit:]
    
    def calculate_allocation_drift(self) -> Dict:
        """Calculate how much allocations have drifted from target"""
        
        if not self.allocation_history:
            return {"drift": 0}
        
        latest = self.allocation_history[-1]["to"]
        
        # Compare to last 5 records
        recent_allocations = [h["to"] for h in self.allocation_history[-5:]]
        if not recent_allocations:
            return {"drift": 0}
        
        drifts = {}
        for strategy in latest.keys():
            values = [a.get(strategy, 0) for a in recent_allocations]
            if len(values) > 1:
                drifts[strategy] = max(values) - min(values)
        
        return {
            "total_drift": sum(drifts.values()),
            "strategy_drifts": drifts,
            "timestamp": datetime.now().isoformat()
        }
    
    # ========================================================================
    # RISK TRACKING
    # ========================================================================
    
    def track_risk_assessment(
        self,
        portfolio_risk: Dict,
        market_conditions: Dict,
        recommended_action: str
    ) -> Dict:
        """Track risk assessments over time"""
        
        risk_record = {
            "portfolio_risk": portfolio_risk,
            "market_conditions": market_conditions,
            "recommended_action": recommended_action,
            "timestamp": datetime.now().isoformat()
        }
        
        self.risk_history.append(risk_record)
        return risk_record
    
    def get_risk_trend(self, period_days: int = 7) -> Dict:
        """Get risk trend over period"""
        
        cutoff_time = datetime.now() - timedelta(days=period_days)
        relevant_history = [
            r for r in self.risk_history
            if datetime.fromisoformat(r["timestamp"]) > cutoff_time
        ]
        
        if not relevant_history:
            return {"error": "No risk data available"}
        
        risk_scores = [
            r["portfolio_risk"].get("portfolio_risk", 0.5)
            for r in relevant_history
        ]
        
        return {
            "period_days": period_days,
            "data_points": len(relevant_history),
            "current_risk": risk_scores[-1] if risk_scores else 0.5,
            "average_risk": statistics.mean(risk_scores) if risk_scores else 0.5,
            "max_risk": max(risk_scores) if risk_scores else 0.5,
            "min_risk": min(risk_scores) if risk_scores else 0.5,
            "risk_trend": "increasing" if len(risk_scores) > 1 and risk_scores[-1] > risk_scores[0] else "decreasing",
            "timestamp": datetime.now().isoformat()
        }
    
    # ========================================================================
    # REBALANCING TRACKING
    # ========================================================================
    
    def track_rebalance(
        self,
        from_allocation: Dict[str, float],
        to_allocation: Dict[str, float],
        gas_cost: Optional[float] = None,
        success: bool = True
    ) -> Dict:
        """Track rebalancing events"""
        
        rebalance_record = {
            "from_allocation": from_allocation,
            "to_allocation": to_allocation,
            "gas_cost": gas_cost,
            "success": success,
            "timestamp": datetime.now().isoformat()
        }
        
        self.rebalance_history.append(rebalance_record)
        return rebalance_record
    
    def get_rebalance_statistics(self) -> Dict:
        """Get rebalancing statistics"""
        
        if not self.rebalance_history:
            return {"total_rebalances": 0}
        
        successful = [r for r in self.rebalance_history if r["success"]]
        total_gas = sum([r["gas_cost"] or 0 for r in successful])
        
        return {
            "total_rebalances": len(self.rebalance_history),
            "successful_rebalances": len(successful),
            "failed_rebalances": len(self.rebalance_history) - len(successful),
            "success_rate": len(successful) / len(self.rebalance_history) if self.rebalance_history else 0,
            "total_gas_cost": total_gas,
            "average_gas_per_rebalance": total_gas / len(successful) if successful else 0,
            "timestamp": datetime.now().isoformat()
        }
    
    # ========================================================================
    # REPORTING
    # ========================================================================
    
    def generate_daily_report(self) -> Dict:
        """Generate daily performance report"""
        
        daily_metrics = self.get_performance_metrics(period_days=1)
        allocation_drift = self.calculate_allocation_drift()
        risk_trend = self.get_risk_trend(period_days=1)
        rebalance_stats = self.get_rebalance_statistics()
        
        return {
            "report_date": datetime.now().isoformat(),
            "performance": daily_metrics,
            "allocation_drift": allocation_drift,
            "risk_trend": risk_trend,
            "rebalancing": rebalance_stats,
            "summary": self._generate_summary(daily_metrics, risk_trend)
        }
    
    def generate_weekly_report(self) -> Dict:
        """Generate weekly performance report"""
        
        weekly_metrics = self.get_performance_metrics(period_days=7)
        allocation_drift = self.calculate_allocation_drift()
        risk_trend = self.get_risk_trend(period_days=7)
        rebalance_stats = self.get_rebalance_statistics()
        
        return {
            "report_date": datetime.now().isoformat(),
            "period": "weekly",
            "performance": weekly_metrics,
            "allocation_drift": allocation_drift,
            "risk_trend": risk_trend,
            "rebalancing": rebalance_stats,
            "summary": self._generate_summary(weekly_metrics, risk_trend)
        }
    
    def generate_monthly_report(self) -> Dict:
        """Generate monthly performance report"""
        
        monthly_metrics = self.get_performance_metrics(period_days=30)
        allocation_drift = self.calculate_allocation_drift()
        risk_trend = self.get_risk_trend(period_days=30)
        rebalance_stats = self.get_rebalance_statistics()
        
        return {
            "report_date": datetime.now().isoformat(),
            "period": "monthly",
            "performance": monthly_metrics,
            "allocation_drift": allocation_drift,
            "risk_trend": risk_trend,
            "rebalancing": rebalance_stats,
            "summary": self._generate_summary(monthly_metrics, risk_trend)
        }
    
    def _generate_summary(self, metrics: Dict, risk_trend: Dict) -> Dict:
        """Generate summary insights"""
        
        apy_data = metrics.get("apy", {})
        tvl_data = metrics.get("tvl", {})
        
        return {
            "current_apy": f"{apy_data.get('current', 0):.2f}%",
            "average_apy": f"{apy_data.get('average', 0):.2f}%",
            "apy_volatility": f"{apy_data.get('stdev', 0):.2f}%",
            "current_tvl": f"${tvl_data.get('current', 0)/1e6:.2f}M",
            "tvl_change": f"${tvl_data.get('total_change', 0)/1e6:.2f}M",
            "risk_level": risk_trend.get("risk_trend", "stable"),
            "insights": self._generate_insights(metrics, risk_trend)
        }
    
    def _generate_insights(self, metrics: Dict, risk_trend: Dict) -> List[str]:
        """Generate actionable insights"""
        
        insights = []
        apy_data = metrics.get("apy", {})
        tvl_data = metrics.get("tvl", {})
        
        # APY insights
        if apy_data.get("stdev", 0) > 0.5:
            insights.append("High APY volatility - consider risk reduction")
        
        if apy_data.get("current", 0) < apy_data.get("average", 0) - 0.5:
            insights.append("APY below average - rebalancing may improve returns")
        
        # TVL insights
        if tvl_data.get("total_change", 0) < 0:
            insights.append("TVL declining - monitor user retention")
        
        # Risk insights
        if risk_trend.get("risk_trend") == "increasing":
            insights.append("Risk increasing - consider defensive allocation")
        
        if not insights:
            insights.append("Performance stable - continue current strategy")
        
        return insights
    
    def get_historical_data(self, days: int = 30) -> List[Dict]:
        """Get historical performance data"""
        cutoff_time = datetime.now() - timedelta(days=days)
        return [
            p for p in self.performance_history
            if datetime.fromisoformat(p["timestamp"]) > cutoff_time
        ]
    
    def calculate_statistics(self) -> Dict:
        """Calculate comprehensive statistics"""
        if not self.performance_history:
            return {"error": "No performance data"}
        
        apys = [p["apy"] for p in self.performance_history]
        tvls = [p["tvl"] for p in self.performance_history]
        
        return {
            "apy_stats": {
                "average": statistics.mean(apys),
                "median": statistics.median(apys),
                "max": max(apys),
                "min": min(apys),
                "stdev": statistics.stdev(apys) if len(apys) > 1 else 0
            },
            "tvl_stats": {
                "average": statistics.mean(tvls),
                "median": statistics.median(tvls),
                "max": max(tvls),
                "min": min(tvls),
                "current": tvls[-1] if tvls else 0
            },
            "total_data_points": len(self.performance_history),
            "timestamp": datetime.now().isoformat()
        }

