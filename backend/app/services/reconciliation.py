"""
Transaction Reconciliation Service
Reconciles pending transactions with M-Pesa status
"""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from django.utils import timezone
from django.db.models import Q
import json

from app.models import Transaction, Alert
from app.services.mpesa import MPesaService

logger = logging.getLogger(__name__)


class TransactionReconciliationService:
    """Reconcile transactions with M-Pesa"""
    
    def __init__(self):
        self.mpesa_service = MPesaService()
    
    def reconcile_pending_deposits(self, hours=24):
        """
        Reconcile deposit transactions pending for more than X hours
        Queries M-Pesa API to get actual status
        """
        cutoff_time = timezone.now() - timedelta(hours=hours)
        
        pending_deposits = Transaction.objects.filter(
            transaction_type='deposit',
            payment_method='mpesa',
            status='pending',
            created_at__lt=cutoff_time,
            mpesa_checkout_id__isnull=False
        )
        
        reconciled_count = 0
        errors = []
        
        for transaction in pending_deposits:
            try:
                result = self.mpesa_service.query_payment_status(
                    transaction.mpesa_checkout_id
                )
                
                if result.get('success'):
                    transaction.status = 'completed'
                    # Update portfolio
                    try:
                        portfolio = transaction.user.portfolio
                        portfolio.current_balance += transaction.amount
                        portfolio.total_deposited += transaction.amount
                        portfolio.save()
                    except Exception as e:
                        logger.error(f"Portfolio update failed: {str(e)}")
                    
                    Alert.objects.create(
                        user=transaction.user,
                        alert_type='deposit_reconciled',
                        severity='info',
                        title='Deposit Reconciled',
                        message=f'Your pending deposit of KES {transaction.amount} has been confirmed.'
                    )
                else:
                    result_code = result.get('result_code')
                    if result_code and result_code != '0':
                        transaction.status = 'failed'
                        transaction.error_message = result.get('result_desc', 'Payment failed')
                        
                        Alert.objects.create(
                            user=transaction.user,
                            alert_type='deposit_failed',
                            severity='warning',
                            title='Deposit Failed',
                            message=f'Your deposit could not be completed: {transaction.error_message}'
                        )
                
                transaction.save()
                reconciled_count += 1
                logger.info(f"Reconciled transaction {transaction.id}")
                
            except Exception as e:
                error_msg = f"Reconciliation failed for transaction {transaction.id}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        return {
            'reconciled_count': reconciled_count,
            'total_checked': pending_deposits.count(),
            'errors': errors
        }
    
    def reconcile_pending_withdrawals(self, hours=24):
        """
        Reconcile withdrawal transactions pending for more than X hours
        """
        cutoff_time = timezone.now() - timedelta(hours=hours)
        
        pending_withdrawals = Transaction.objects.filter(
            transaction_type='withdraw',
            status='pending',
            created_at__lt=cutoff_time
        )
        
        reconciled_count = 0
        errors = []
        
        for transaction in pending_withdrawals:
            try:
                # Try to query status via tx_hash if available
                if transaction.tx_hash:
                    result = self.mpesa_service.query_payment_status(
                        transaction.tx_hash
                    )
                    
                    if result.get('success'):
                        transaction.status = 'completed'
                    else:
                        # Mark as failed and refund
                        transaction.status = 'failed'
                        portfolio = transaction.user.portfolio
                        portfolio.current_balance += transaction.amount
                        portfolio.save()
                        
                        Alert.objects.create(
                            user=transaction.user,
                            alert_type='withdrawal_failed',
                            severity='warning',
                            title='Withdrawal Failed',
                            message=f'Your withdrawal was unsuccessful. KES {transaction.amount} has been refunded.'
                        )
                    
                    transaction.save()
                    reconciled_count += 1
                    
            except Exception as e:
                error_msg = f"Withdrawal reconciliation failed for {transaction.id}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        return {
            'reconciled_count': reconciled_count,
            'total_checked': pending_withdrawals.count(),
            'errors': errors
        }
    
    def reconcile_all_transactions(self, hours=24):
        """Reconcile all pending transactions"""
        deposits_result = self.reconcile_pending_deposits(hours)
        withdrawals_result = self.reconcile_pending_withdrawals(hours)
        
        return {
            'deposits': deposits_result,
            'withdrawals': withdrawals_result,
            'total_reconciled': deposits_result['reconciled_count'] + withdrawals_result['reconciled_count']
        }
    
    def verify_transaction_completion(self, transaction_id):
        """
        Verify if a specific transaction has been completed
        Returns: bool
        """
        try:
            transaction = Transaction.objects.get(id=transaction_id)
            
            if transaction.status == 'completed':
                return True
            
            if transaction.transaction_type == 'deposit' and transaction.mpesa_checkout_id:
                result = self.mpesa_service.query_payment_status(
                    transaction.mpesa_checkout_id
                )
                return result.get('success', False)
            
            return False
            
        except Transaction.DoesNotExist:
            logger.warning(f"Transaction {transaction_id} not found")
            return False
