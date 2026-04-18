"""
Main entry point for AfriYield AI Yield Optimization Engine
"""

import os
import sys
import time
import logging
from datetime import datetime
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import AI components
from src.optimizer import YieldOptimizer
from src.monitor import YieldMonitor
from src.risk_scorer import RiskScorer
from src.config import MONITORING

load_dotenv()


class AfriYieldAIEngine:
    """Main AI Engine orchestrator"""
    
    def __init__(self):
        """Initialize AI engine components"""
        logger.info("🤖 Initializing AfriYield AI Engine...")
        
        self.optimizer = YieldOptimizer()
        self.monitor = YieldMonitor()
        self.last_market_update = None
        self.last_rebalance_check = None
        self.running = False
    
    def print_header(self):
        """Print engine header"""
        print("\n" + "=" * 60)
        print("🏆 AFRIYIELD AI YIELD OPTIMIZATION ENGINE")
        print("=" * 60)
        print("Phase 3: Autonomous Yield Optimization")
        print(f"Started: {datetime.now().isoformat()}")
        print("=" * 60 + "\n")
    
    def run_market_update_cycle(self) -> bool:
        """Run market data update cycle"""
        try:
            logger.info("📊 Fetching market data...")
            market_data = self.optimizer.fetch_market_data()
            
            # Log market summary
            eth_price = market_data.get("eth_price", {})
            staking_apy = market_data.get("staking_apy", {})
            volatility = market_data.get("volatility", {})
            
            logger.info(f"💰 ETH Price: ${eth_price.get('price', 'N/A')}")
            logger.info(f"📈 Staking APY: {staking_apy.get('lido_apy', 'N/A')}%")
            logger.info(f"📊 30-day Volatility: {volatility.get('volatility_30d', 'N/A')}%")
            
            self.last_market_update = datetime.now()
            return True
        except Exception as e:
            logger.error(f"Error in market update: {e}")
            return False
    
    def run_optimization_cycle(self) -> bool:
        """Run optimization cycle"""
        try:
            logger.info("🔄 Running optimization cycle...")
            
            # Run complete optimization
            result = self.optimizer.run_optimization_cycle()
            
            if result.get("cycle_completed"):
                # Log results
                performance = result.get("performance", {})
                recommended_action = result.get("recommended_action", {})
                target_allocation = result.get("target_allocation", {})
                
                logger.info(f"✅ Optimization Complete")
                logger.info(f"   Action: {recommended_action}")
                logger.info(f"   Target Allocation:")
                logger.info(f"      Staking: {target_allocation.get('staking', 0)*100:.0f}%")
                logger.info(f"      Lending: {target_allocation.get('lending', 0)*100:.0f}%")
                logger.info(f"      LP: {target_allocation.get('lp', 0)*100:.0f}%")
                logger.info(f"   Portfolio APY: {performance.get('portfolio_apy', 0):.2f}%")
                
                # Track performance using real market TVL data
                allocation = self.optimizer.current_allocation
                tvl_data = self.optimizer.current_market_data.get('tvl_data', {})
                total_tvl = tvl_data.get('total_defi_tvl') or tvl_data.get('total', 0) or 0
                self.monitor.track_performance(
                    tvl=total_tvl,
                    current_apy=performance.get('portfolio_apy', 0),
                    allocation=allocation,
                    strategy_breakdown={
                        'staking': allocation.get('staking', 0),
                        'lending': allocation.get('lending', 0),
                        'lp': allocation.get('lp', 0)
                    }
                )
                
                # Monitor risks
                risks = result.get("risks", {})
                portfolio_risk = risks.get("portfolio_risk", {})
                self.monitor.track_risk_assessment(
                    portfolio_risk=portfolio_risk,
                    market_conditions=risks.get("market_conditions", {}),
                    recommended_action=recommended_action
                )
                
                return True
            else:
                logger.error(f"Optimization failed: {result.get('error', 'Unknown error')}")
                return False
        
        except Exception as e:
            logger.error(f"Error in optimization cycle: {e}")
            return False
    
    def run_rebalance_check_cycle(self) -> bool:
        """Run rebalance check cycle"""
        try:
            logger.info("⚖️  Checking rebalance conditions...")
            
            # Calculate target allocation
            apy_data = self.optimizer.get_apy_data()
            target = self.optimizer.calculate_optimal_allocation()
            
            # Check if rebalancing needed
            should_rebalance, reason = self.optimizer.should_rebalance(target)
            
            if should_rebalance:
                logger.info(f"🔄 {reason}")
                
                # Execute rebalance
                result = self.optimizer.execute_rebalance(target)
                
                if result.get("success"):
                    logger.info("✅ Rebalance executed successfully")
                    
                    # Track rebalance
                    plan = result.get("plan", {})
                    self.monitor.track_rebalance(
                        from_allocation=plan.get("current_allocation", {}),
                        to_allocation=plan.get("target_allocation", {}),
                        gas_cost=plan.get("estimated_gas_wei"),
                        success=True
                    )
                    
                    return True
                else:
                    logger.warning(f"Rebalance failed: {result.get('reason')}")
                    return False
            else:
                logger.info(f"⏸️  {reason}")
                return False
        
        except Exception as e:
            logger.error(f"Error in rebalance check: {e}")
            return False
    
    def log_performance_report(self):
        """Log current performance report"""
        try:
            logger.info("📊 Generating performance report...")
            
            metrics = self.monitor.get_performance_metrics(period_days=1)
            stats = self.monitor.calculate_statistics()
            
            logger.info("Performance Summary:")
            if metrics.get("apy"):
                logger.info(f"   APY: {metrics['apy'].get('current', 0):.2f}% (avg: {metrics['apy'].get('average', 0):.2f}%)")
            
            if stats.get("apy_stats"):
                logger.info(f"   7-day Average APY: {stats['apy_stats'].get('average', 0):.2f}%")
                logger.info(f"   APY Range: {stats['apy_stats'].get('min', 0):.2f}% - {stats['apy_stats'].get('max', 0):.2f}%")
        
        except Exception as e:
            logger.error(f"Error generating report: {e}")
    
    def run_daemon(self):
        """Run AI engine as daemon"""
        self.print_header()
        self.running = True
        
        logger.info("🚀 Starting AI Engine daemon...")
        logger.info(f"   Market Update Interval: {MONITORING['update_interval']}s")
        logger.info(f"   Rebalance Check Interval: {MONITORING['rebalance_check_interval']}s")
        
        cycle_count = 0
        
        try:
            while self.running:
                cycle_count += 1
                current_time = datetime.now()
                
                logger.info(f"\n🔄 Cycle #{cycle_count} - {current_time.isoformat()}")
                
                # Market data update (every 5 minutes)
                if not self.last_market_update or \
                   (current_time - self.last_market_update).total_seconds() > MONITORING['update_interval']:
                    self.run_market_update_cycle()
                    self.run_optimization_cycle()
                
                # Rebalance check (every hour)
                if not self.last_rebalance_check or \
                   (current_time - self.last_rebalance_check).total_seconds() > MONITORING['rebalance_check_interval']:
                    self.run_rebalance_check_cycle()
                    self.last_rebalance_check = current_time
                
                # Performance report (daily)
                if cycle_count % 288 == 0:  # Every 288 cycles (24 hours with 5-min intervals)
                    self.log_performance_report()
                    daily_report = self.monitor.generate_daily_report()
                    logger.info(f"Daily Report: {daily_report.get('summary')}")
                
                # Sleep before next cycle
                logger.info(f"⏳ Sleeping for {MONITORING['update_interval']}s...")
                time.sleep(MONITORING['update_interval'])
        
        except KeyboardInterrupt:
            logger.info("⏹️  Shutting down AI Engine...")
            self.running = False
        except Exception as e:
            logger.error(f"Fatal error: {e}")
            self.running = False
    
    def run_single_cycle(self):
        """Run a single optimization cycle for testing"""
        self.print_header()
        
        logger.info("🔄 Running single optimization cycle...")
        
        self.run_market_update_cycle()
        self.run_optimization_cycle()
        self.run_rebalance_check_cycle()
        self.log_performance_report()
        
        logger.info("✅ Single cycle complete")


def main():
    """Main entry point"""
    engine = AfriYieldAIEngine()
    
    # Check for command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        # Run single cycle
        engine.run_single_cycle()
    else:
        # Run daemon
        engine.run_daemon()


if __name__ == "__main__":
    main()
