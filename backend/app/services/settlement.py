"""
Settlement Service
Handles settlement reports and fund reconciliation
"""

import logging
from datetime import datetime, timedelta, date
from decimal import Decimal
from django.utils import timezone
from django.db.models import Sum, Q, Count
import json
import csv
from io import StringIO

from app.models import Transaction, UserProfile, Portfolio, Alert

logger = logging.getLogger(__name__)


class SettlementService:
    """Generate settlement reports and process fund settlements"""
    
    @staticmethod
    def get_daily_settlement(settlement_date=None):
        """
        Get daily settlement report for a specific date
        Includes all deposits, withdrawals, yields, and fees
        """
        if settlement_date is None:
            settlement_date = date.today()
        
        if isinstance(settlement_date, datetime):
            settlement_date = settlement_date.date()
        
        # Get date range
        start_of_day = timezone.make_aware(datetime.combine(settlement_date, datetime.min.time()))
        end_of_day = timezone.make_aware(datetime.combine(settlement_date, datetime.max.time()))
        
        transactions = Transaction.objects.filter(
            created_at__gte=start_of_day,
            created_at__lte=end_of_day
        )
        
        # Aggregate by transaction type
        deposit_summary = transactions.filter(
            transaction_type='deposit',
            status='completed'
        ).aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        withdraw_summary = transactions.filter(
            transaction_type='withdraw',
            status='completed'
        ).aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        yield_summary = transactions.filter(
            transaction_type='yield',
            status='completed'
        ).aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        fee_summary = transactions.filter(
            transaction_type='fee',
            status='completed'
        ).aggregate(
            total=Sum('amount'),
            count=Count('id')
        )
        
        mpesa_deposits = transactions.filter(
            transaction_type='deposit',
            payment_method='mpesa',
            status='completed'
        ).aggregate(total=Sum('amount'))
        
        crypto_deposits = transactions.filter(
            transaction_type='deposit',
            payment_method='crypto',
            status='completed'
        ).aggregate(total=Sum('amount'))
        
        net_flow = (
            (deposit_summary.get('total') or Decimal('0'))
            - (withdraw_summary.get('total') or Decimal('0'))
            + (yield_summary.get('total') or Decimal('0'))
            - (fee_summary.get('total') or Decimal('0'))
        )
        
        return {
            'settlement_date': settlement_date.isoformat(),
            'deposits': {
                'total': float(deposit_summary.get('total') or 0),
                'count': deposit_summary.get('count') or 0,
                'mpesa': float(mpesa_deposits.get('total') or 0),
                'crypto': float(crypto_deposits.get('total') or 0)
            },
            'withdrawals': {
                'total': float(withdraw_summary.get('total') or 0),
                'count': withdraw_summary.get('count') or 0
            },
            'yields': {
                'total': float(yield_summary.get('total') or 0),
                'count': yield_summary.get('count') or 0
            },
            'fees': {
                'total': float(fee_summary.get('total') or 0),
                'count': fee_summary.get('count') or 0
            },
            'net_flow': float(net_flow),
            'transaction_count': transactions.count(),
            'completed_count': transactions.filter(status='completed').count(),
            'failed_count': transactions.filter(status='failed').count(),
            'pending_count': transactions.filter(status='pending').count()
        }
    
    @staticmethod
    def get_period_settlement(start_date, end_date):
        """Get settlement report for a period"""
        if isinstance(start_date, date) and not isinstance(start_date, datetime):
            start_date = timezone.make_aware(datetime.combine(start_date, datetime.min.time()))
        if isinstance(end_date, date) and not isinstance(end_date, datetime):
            end_date = timezone.make_aware(datetime.combine(end_date, datetime.max.time()))
        
        transactions = Transaction.objects.filter(
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        daily_settlements = []
        current_date = start_date.date()
        end_date_only = end_date.date()
        
        while current_date <= end_date_only:
            daily = SettlementService.get_daily_settlement(current_date)
            daily_settlements.append(daily)
            current_date += timedelta(days=1)
        
        # Aggregate totals
        total_deposits = sum(d['deposits']['total'] for d in daily_settlements)
        total_withdrawals = sum(d['withdrawals']['total'] for d in daily_settlements)
        total_yields = sum(d['yields']['total'] for d in daily_settlements)
        total_fees = sum(d['fees']['total'] for d in daily_settlements)
        
        return {
            'period': {
                'start': start_date.date().isoformat(),
                'end': end_date.date().isoformat()
            },
            'summary': {
                'total_deposits': total_deposits,
                'total_withdrawals': total_withdrawals,
                'total_yields': total_yields,
                'total_fees': total_fees,
                'net_flow': total_deposits - total_withdrawals + total_yields - total_fees,
                'total_transactions': len(daily_settlements) > 0 and sum(
                    d['transaction_count'] for d in daily_settlements
                ) or 0
            },
            'daily_breakdown': daily_settlements
        }
    
    @staticmethod
    def get_user_settlement(user, start_date, end_date):
        """Get settlement for a specific user"""
        if isinstance(start_date, date) and not isinstance(start_date, datetime):
            start_date = timezone.make_aware(datetime.combine(start_date, datetime.min.time()))
        if isinstance(end_date, date) and not isinstance(end_date, datetime):
            end_date = timezone.make_aware(datetime.combine(end_date, datetime.max.time()))
        
        transactions = Transaction.objects.filter(
            user=user,
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        deposits = transactions.filter(
            transaction_type='deposit',
            status='completed'
        ).aggregate(total=Sum('amount'))
        
        withdrawals = transactions.filter(
            transaction_type='withdraw',
            status='completed'
        ).aggregate(total=Sum('amount'))
        
        yields = transactions.filter(
            transaction_type='yield',
            status='completed'
        ).aggregate(total=Sum('amount'))
        
        fees = transactions.filter(
            transaction_type='fee',
            status='completed'
        ).aggregate(total=Sum('amount'))
        
        return {
            'user_id': user.id,
            'username': user.username,
            'period': {
                'start': start_date.date().isoformat(),
                'end': end_date.date().isoformat()
            },
            'deposits': float(deposits.get('total') or 0),
            'withdrawals': float(withdrawals.get('total') or 0),
            'yields': float(yields.get('total') or 0),
            'fees': float(fees.get('total') or 0),
            'net': float(
                (deposits.get('total') or Decimal('0'))
                - (withdrawals.get('total') or Decimal('0'))
                + (yields.get('total') or Decimal('0'))
                - (fees.get('total') or Decimal('0'))
            ),
            'transaction_count': transactions.count()
        }
    
    @staticmethod
    def generate_settlement_csv(start_date, end_date):
        """Generate CSV report of settlement"""
        settlement_data = SettlementService.get_period_settlement(start_date, end_date)
        
        output = StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=['Date', 'Deposits', 'Withdrawals', 'Yields', 'Fees', 'Net Flow']
        )
        
        writer.writeheader()
        
        for daily in settlement_data['daily_breakdown']:
            writer.writerow({
                'Date': daily['settlement_date'],
                'Deposits': daily['deposits']['total'],
                'Withdrawals': daily['withdrawals']['total'],
                'Yields': daily['yields']['total'],
                'Fees': daily['fees']['total'],
                'Net Flow': daily['net_flow']
            })
        
        return output.getvalue()
    
    @staticmethod
    def process_settlement_alerts():
        """Create alerts for settlement notifications"""
        today = date.today()
        settlement = SettlementService.get_daily_settlement(today)
        
        if settlement['failed_count'] > 0:
            logger.warning(f"Settlement alert: {settlement['failed_count']} failed transactions today")
            # Could notify admin user
        
        return settlement
    
    @staticmethod
    def reconcile_balances():
        """
        Reconcile all user balances with transaction history
        Ensures data integrity
        """
        from django.contrib.auth.models import User
        
        issues = []
        reconciled = 0
        
        for user in User.objects.filter(profile__isnull=False):
            try:
                portfolio = user.portfolio
                
                # Calculate expected balance
                transactions = Transaction.objects.filter(
                    user=user,
                    status='completed'
                )
                
                expected_balance = Decimal('0')
                
                for tx in transactions:
                    if tx.transaction_type == 'deposit':
                        expected_balance += tx.amount
                    elif tx.transaction_type == 'withdraw':
                        expected_balance -= tx.amount
                    elif tx.transaction_type == 'yield':
                        expected_balance += tx.amount
                    elif tx.transaction_type == 'fee':
                        expected_balance -= tx.amount
                
                # Check if balance matches
                if portfolio.current_balance != expected_balance:
                    issues.append({
                        'user_id': user.id,
                        'username': user.username,
                        'current_balance': float(portfolio.current_balance),
                        'expected_balance': float(expected_balance),
                        'difference': float(expected_balance - portfolio.current_balance)
                    })
                else:
                    reconciled += 1
                
            except Exception as e:
                logger.error(f"Balance reconciliation failed for user {user.id}: {str(e)}")
        
        return {
            'reconciled': reconciled,
            'issues': issues,
            'issue_count': len(issues)
        }
