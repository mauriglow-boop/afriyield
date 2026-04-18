"""
Celery tasks for async processing
Handles transaction reconciliation, status checks, and settlements
"""

import logging
from celery import shared_task
from datetime import datetime, timedelta
from django.utils import timezone
from decimal import Decimal

from app.models import Transaction, Alert, Portfolio
from app.services.reconciliation import TransactionReconciliationService
from app.services.settlement import SettlementService
from app.services.mpesa import MPesaService

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def reconcile_pending_transactions(self):
    """
    Periodically reconcile pending transactions with M-Pesa
    Retries up to 3 times on failure
    """
    try:
        service = TransactionReconciliationService()
        result = service.reconcile_all_transactions(hours=24)
        
        logger.info(f"Transaction reconciliation completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Transaction reconciliation failed: {str(e)}")
        # Exponential backoff retry
        raise self.retry(exc=e, countdown=5 ** self.request.retries)


@shared_task(bind=True, max_retries=2)
def process_settlement(self):
    """
    Daily settlement processing
    Generates settlement report and alerts
    """
    try:
        settlement = SettlementService.process_settlement_alerts()
        
        # Verify balances
        reconciliation = SettlementService.reconcile_balances()
        
        logger.info(f"Settlement processed: {settlement}")
        logger.info(f"Balance reconciliation: {reconciliation}")
        
        return {
            'settlement': settlement,
            'reconciliation': reconciliation
        }
        
    except Exception as e:
        logger.error(f"Settlement processing failed: {str(e)}")
        raise self.retry(exc=e, countdown=60 * self.request.retries)


@shared_task(bind=True, max_retries=3)
def check_transaction_status(self):
    """
    Check status of old pending transactions
    Updates status based on M-Pesa query
    """
    try:
        service = TransactionReconciliationService()
        mpesa_service = MPesaService()
        
        # Get transactions pending for more than 2 hours
        cutoff = timezone.now() - timedelta(hours=2)
        pending = Transaction.objects.filter(
            status='pending',
            created_at__lt=cutoff
        )
        
        checked_count = 0
        updated_count = 0
        
        for tx in pending[:100]:  # Limit to 100 per task
            try:
                if tx.transaction_type == 'deposit' and tx.mpesa_checkout_id:
                    result = mpesa_service.query_payment_status(tx.mpesa_checkout_id)
                    
                    if result.get('success'):
                        tx.status = 'completed'
                        # Update portfolio
                        portfolio = tx.user.portfolio
                        portfolio.current_balance += tx.amount
                        portfolio.total_deposited += tx.amount
                        portfolio.save()
                        updated_count += 1
                    else:
                        result_code = result.get('result_code')
                        if result_code and result_code != '0':
                            tx.status = 'failed'
                            tx.error_message = result.get('result_desc')
                            updated_count += 1
                    
                    tx.save()
                    
                checked_count += 1
                
            except Exception as e:
                logger.warning(f"Could not check transaction {tx.id}: {str(e)}")
        
        result = {
            'checked': checked_count,
            'updated': updated_count
        }
        
        logger.info(f"Transaction status check completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Transaction status check failed: {str(e)}")
        raise self.retry(exc=e, countdown=5 ** self.request.retries)


@shared_task
def poll_mpesa_transaction(transaction_id):
    """
    Poll M-Pesa for a specific transaction's status
    Used immediately after deposit initiation
    """
    try:
        tx = Transaction.objects.get(id=transaction_id)
        
        if tx.status != 'pending':
            logger.info(f"Transaction {transaction_id} already has status: {tx.status}")
            return {'status': tx.status}
        
        mpesa_service = MPesaService()
        
        if tx.transaction_type == 'deposit' and tx.mpesa_checkout_id:
            result = mpesa_service.query_payment_status(tx.mpesa_checkout_id)
            
            if result.get('success'):
                tx.status = 'completed'
                
                # Update portfolio
                portfolio = tx.user.portfolio
                portfolio.current_balance += tx.amount
                portfolio.total_deposited += tx.amount
                portfolio.save()
                
                # Create alert
                Alert.objects.create(
                    user=tx.user,
                    alert_type='deposit_success',
                    severity='info',
                    title='Deposit Processed',
                    message=f'Your M-Pesa deposit of KES {tx.amount} has been processed.'
                )
                
                logger.info(f"Transaction {transaction_id} completed via polling")
                
            else:
                logger.warning(f"Polling returned failure for transaction {transaction_id}")
            
            tx.save()
            return {'status': tx.status}
        
        return {'status': 'pending'}
        
    except Transaction.DoesNotExist:
        logger.error(f"Transaction {transaction_id} not found")
        return {'error': 'Transaction not found'}
    except Exception as e:
        logger.error(f"M-Pesa polling failed for transaction {transaction_id}: {str(e)}")
        return {'error': str(e)}


@shared_task
def create_daily_settlement_report():
    """Create and store daily settlement report"""
    try:
        settlement = SettlementService.get_daily_settlement()
        logger.info(f"Daily settlement report: {settlement}")
        return settlement
    except Exception as e:
        logger.error(f"Failed to create settlement report: {str(e)}")
        return {'error': str(e)}


@shared_task
def process_failed_transaction_recovery(hours=48):
    """
    Attempt to recover failed transactions
    Retry if user has sufficient balance
    """
    try:
        failed = Transaction.objects.filter(
            status='failed',
            created_at__gte=timezone.now() - timedelta(hours=hours)
        )
        
        recovered = 0
        
        for tx in failed:
            try:
                if tx.transaction_type == 'withdraw':
                    # Check if balance is available for retry
                    portfolio = tx.user.portfolio
                    if portfolio.current_balance >= tx.amount:
                        # Reset to pending to allow retry
                        tx.status = 'pending'
                        tx.error_message = ''
                        tx.save()
                        recovered += 1
                        
                        Alert.objects.create(
                            user=tx.user,
                            alert_type='withdrawal_retry',
                            severity='info',
                            title='Withdrawal Retry',
                            message='Your failed withdrawal has been queued for retry.'
                        )
                        
            except Exception as e:
                logger.warning(f"Could not recover transaction {tx.id}: {str(e)}")
        
        logger.info(f"Failed transaction recovery: {recovered} transactions recovered")
        return {'recovered': recovered, 'checked': failed.count()}
        
    except Exception as e:
        logger.error(f"Failed transaction recovery error: {str(e)}")
        return {'error': str(e)}


@shared_task
def notify_inactive_alerts():
    """Notify users of alerts older than 7 days"""
    try:
        from django.contrib.auth.models import User
        
        cutoff = timezone.now() - timedelta(days=7)
        inactive_alerts = Alert.objects.filter(
            created_at__lt=cutoff,
            is_read=False
        )
        
        notified_users = set()
        
        for alert in inactive_alerts[:1000]:  # Limit notifications
            notified_users.add(alert.user_id)
            # Email notification could be sent here
        
        logger.info(f"Notified {len(notified_users)} users of inactive alerts")
        return {'notified_users': len(notified_users)}
        
    except Exception as e:
        logger.error(f"Alert notification error: {str(e)}")
        return {'error': str(e)}


# ============================================================================
# AI ENGINE OPTIMIZATION TASKS
# ============================================================================

@shared_task(bind=True, max_retries=3)
def run_market_analysis_cycle(self):
    """
    Run market analysis every 5 minutes
    Updates market conditions and volatility metrics
    """
    try:
        from app.services.ai_integration import AIIntegrationService
        
        logger.info("🔄 Running market analysis cycle...")
        
        ai_service = AIIntegrationService()
        market_data = ai_service.get_market_analysis()
        
        logger.info(f"""
        📊 Market Analysis Complete:
        - Volatility: {market_data['market_volatility']:.2%}
        - Risk Level: {market_data['risk_level']:.2f}
        - Condition: {market_data['market_condition']}
        """)
        
        return {
            'status': 'success',
            'timestamp': str(timezone.now()),
            'market_data': market_data
        }
    
    except Exception as exc:
        logger.error(f"Market analysis failed: {exc}")
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=3)
def check_all_portfolios_for_rebalance(self):
    """
    Check all user portfolios for rebalancing needs
    Run every 1 hour
    """
    try:
        from app.services.ai_integration import AIIntegrationService
        from django.contrib.auth.models import User
        
        logger.info("⚖️  Checking all portfolios for rebalancing...")
        
        ai_service = AIIntegrationService()
        
        rebalanced_count = 0
        recommended_count = 0
        
        # Check each user's portfolio
        for user in User.objects.filter(is_active=True):
            try:
                portfolio = Portfolio.objects.get(user=user)
                
                current_allocation = {
                    'staking': float(portfolio.allocation_staking),
                    'lending': float(portfolio.allocation_lending),
                    'lp': float(portfolio.allocation_lp)
                }
                
                should_rebalance, signal = ai_service.get_rebalance_signal(current_allocation)
                
                if should_rebalance:
                    # Create alert for user
                    Alert.objects.create(
                        user=user,
                        alert_type='rebalance_recommended',
                        title='🤖 AI Recommends Rebalancing',
                        message=f"Market conditions changed. Consider rebalancing your portfolio. {signal['reason']}",
                        related_data={
                            'target_allocation': signal['target_allocation'],
                            'current_allocation': current_allocation,
                            'confidence': signal['confidence'],
                            'auto_rebalance_url': '/api/ai/auto-rebalance/'
                        }
                    )
                    recommended_count += 1
                    
                    # Optionally auto-rebalance if confidence is very high
                    if signal['confidence'] > 0.95 and portfolio.allocation_staking > 0:
                        try:
                            _execute_auto_rebalance(user, signal)
                            rebalanced_count += 1
                        except Exception as e:
                            logger.warning(f"Auto-rebalance skipped for user {user.id}: {e}")
            
            except Portfolio.DoesNotExist:
                continue
            except Exception as e:
                logger.error(f"Error checking portfolio for user {user.id}: {e}")
                continue
        
        logger.info(f"""
        ✅ Portfolio Check Complete:
        - Recommended rebalance: {recommended_count}
        - Auto-rebalanced: {rebalanced_count}
        """)
        
        return {
            'status': 'success',
            'recommended': recommended_count,
            'auto_rebalanced': rebalanced_count
        }
    
    except Exception as exc:
        logger.error(f"Portfolio rebalance check failed: {exc}")
        raise self.retry(exc=exc, countdown=300)


@shared_task(bind=True, max_retries=3)
def assess_system_risks(self):
    """
    Assess systemic risks across all portfolios
    Generate risk alerts if needed
    Run every 4 hours
    """
    try:
        from app.services.ai_integration import AIIntegrationService
        from django.contrib.auth.models import User
        
        logger.info("🎯 Assessing system risks...")
        
        ai_service = AIIntegrationService()
        market_analysis = ai_service.get_market_analysis()
        
        risk_level = market_analysis['risk_level']
        
        # If high risk, alert all users
        if risk_level > 0.7:
            logger.warning(f"⚠️  HIGH SYSTEM RISK DETECTED: {risk_level:.2f}")
            
            for user in User.objects.filter(is_active=True):
                try:
                    Alert.objects.create(
                        user=user,
                        alert_type='high_market_risk',
                        title='⚠️  High Market Volatility Detected',
                        message=f"Market volatility is elevated ({market_analysis['market_volatility']:.1%}). Consider moving to safer strategies."
                    )
                except Exception as e:
                    logger.error(f"Error creating risk alert for user {user.id}: {e}")
        
        return {
            'status': 'success',
            'risk_level': risk_level,
            'alerts_created': User.objects.filter(is_active=True).count() if risk_level > 0.7 else 0
        }
    
    except Exception as exc:
        logger.error(f"System risk assessment failed: {exc}")
        raise self.retry(exc=exc, countdown=300)


@shared_task(bind=True, max_retries=2)
def generate_daily_ai_report(self):
    """
    Generate daily performance reports using AI analysis
    Run at 00:00 UTC
    """
    try:
        from app.services.ai_integration import AIIntegrationService
        from django.contrib.auth.models import User
        
        logger.info("📊 Generating daily AI performance reports...")
        
        ai_service = AIIntegrationService()
        report_count = 0
        
        for user in User.objects.filter(is_active=True):
            try:
                portfolio = Portfolio.objects.get(user=user)
                
                # Get AI risk assessment
                portfolio_data = {
                    'allocation': {
                        'staking': float(portfolio.allocation_staking),
                        'lending': float(portfolio.allocation_lending),
                        'lp': float(portfolio.allocation_lp)
                    },
                    'protocols': ['staking', 'lending', 'lp'],
                    'total_value': float(portfolio.current_balance)
                }
                
                assessment = ai_service.get_risk_assessment(portfolio_data)
                
                # Create performance summary alert
                Alert.objects.create(
                    user=user,
                    alert_type='daily_report',
                    title='📈 Daily AI Report',
                    message=f"""
                    Portfolio Value: ${float(portfolio.current_balance):.2f}
                    Total Yield: ${float(portfolio.total_yield_earned):.2f}
                    Portfolio APY: {float(portfolio.current_apy):.2f}%
                    Risk Score: {assessment['portfolio_risk_score']:.2f}/1.0
                    """
                )
                
                report_count += 1
            
            except Portfolio.DoesNotExist:
                continue
            except Exception as e:
                logger.error(f"Error generating report for user {user.id}: {e}")
                continue
        
        logger.info(f"✅ Generated {report_count} daily AI reports")
        
        return {
            'status': 'success',
            'reports_generated': report_count
        }
    
    except Exception as exc:
        logger.error(f"Daily AI report generation failed: {exc}")
        raise self.retry(exc=exc, countdown=600)


def _execute_auto_rebalance(user, signal):
    """Helper function to execute auto-rebalance for a user"""
    portfolio = Portfolio.objects.get(user=user)
    target_allocation = signal['target_allocation']
    
    # Save new allocation
    portfolio.allocation_staking = Decimal(str(target_allocation['staking']))
    portfolio.allocation_lending = Decimal(str(target_allocation['lending']))
    portfolio.allocation_lp = Decimal(str(target_allocation['lp']))
    portfolio.last_rebalance = timezone.now()
    portfolio.save()
    
    # Log transaction
    Transaction.objects.create(
        user=user,
        transaction_type='rebalance',
        amount=portfolio.current_balance,
        asset='PORTFOLIO',
        status='completed',
        description=f"Auto-rebalance: {signal['reason']}"
    )
    
    logger.info(f"Auto-rebalanced portfolio for user {user.id}: {target_allocation}")
