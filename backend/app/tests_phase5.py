"""
Phase 5: Advanced M-Pesa Integration Tests
Tests for callbacks, reconciliation, settlement, and async tasks
"""

import pytest
import json
from datetime import datetime, timedelta, date
from decimal import Decimal
from django.utils import timezone
from django.test import TestCase, Client
from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework import status

from app.models import Transaction, UserProfile, Portfolio, Alert
from app.services.callbacks import MPesaCallbackHandler
from app.services.reconciliation import TransactionReconciliationService
from app.services.settlement import SettlementService


class MPesaCallbackHandlerTests(TestCase):
    """Test M-Pesa callback handler"""
    
    def setUp(self):
        """Set up test user and transactions"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            phone_number='254708374149',
            ethereum_address='0x123456789'
        )
        self.portfolio = Portfolio.objects.create(user=self.user)
    
    def test_stk_callback_success(self):
        """Test successful STK push callback"""
        # Create pending transaction
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='processing',
            payment_method='mpesa',
            mpesa_checkout_id='WEB20240131-ABC123'
        )
        
        # Simulate M-Pesa callback
        callback_data = {
            'Body': {
                'stkCallback': {
                    'MerchantRequestID': 'merchant-123',
                    'CheckoutRequestID': 'WEB20240131-ABC123',
                    'ResultCode': 0,
                    'ResultDesc': 'The service request has been processed successfully.',
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'Amount', 'Value': 1000.00},
                            {'Name': 'MpesaReceiptNumber', 'Value': 'NLJ7RT61SV'},
                            {'Name': 'TransactionDate', 'Value': 20240131131521},
                            {'Name': 'PhoneNumber', 'Value': 254708374149}
                        ]
                    }
                }
            }
        }
        
        # Handle callback
        handler = MPesaCallbackHandler()
        result = handler.handle_stk_callback(callback_data)
        
        # Verify transaction status updated
        transaction.refresh_from_db()
        self.assertEqual(transaction.status, 'completed')
        self.assertEqual(transaction.mpesa_receipt_number, 'NLJ7RT61SV')
        
        # Verify portfolio updated
        self.portfolio.refresh_from_db()
        self.assertEqual(self.portfolio.current_balance, Decimal('1000.00'))
        
        # Verify alert created
        alert = Alert.objects.filter(
            user=self.user,
            alert_type='deposit_success'
        ).first()
        self.assertIsNotNone(alert)
    
    def test_stk_callback_failure(self):
        """Test failed STK push callback"""
        # Create pending transaction
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='processing',
            payment_method='mpesa',
            mpesa_checkout_id='WEB20240131-ABC123'
        )
        
        # Simulate M-Pesa callback with failure
        callback_data = {
            'Body': {
                'stkCallback': {
                    'MerchantRequestID': 'merchant-123',
                    'CheckoutRequestID': 'WEB20240131-ABC123',
                    'ResultCode': 1,
                    'ResultDesc': 'Request cancelled by user',
                    'CallbackMetadata': {'Item': []}
                }
            }
        }
        
        # Handle callback
        handler = MPesaCallbackHandler()
        result = handler.handle_stk_callback(callback_data)
        
        # Verify transaction status updated
        transaction.refresh_from_db()
        self.assertEqual(transaction.status, 'failed')
        self.assertIn('cancelled', transaction.error_message.lower())
        
        # Verify alert created
        alert = Alert.objects.filter(
            user=self.user,
            alert_type='deposit_failed'
        ).first()
        self.assertIsNotNone(alert)
    
    def test_b2c_callback_success(self):
        """Test successful B2C callback (withdrawal)"""
        # Create pending withdrawal
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='withdraw',
            amount=Decimal('500.00'),
            asset='ETH',
            status='pending',
            payment_method='crypto',
            metadata=json.dumps({'conversation_id': 'conv-123'})
        )
        
        # Add balance to portfolio
        self.portfolio.current_balance = Decimal('500.00')
        self.portfolio.save()
        
        # Simulate B2C callback
        callback_data = {
            'Result': {
                'ResultType': 0,
                'ResultCode': 0,
                'ResultDesc': 'The service request has been processed successfully.',
                'OriginatorConversationID': 'orig-conv-123',
                'ConversationID': 'conv-123',
                'TransactionID': 'TXN-789',
                'ResultParameters': {
                    'ResultParameter': [
                        {'Key': 'TransactionAmount', 'Value': 500},
                        {'Key': 'TransactionReceipt', 'Value': 'REC-456'},
                        {'Key': 'ReceiverPartyPublicName', 'Value': '+254708374149'},
                        {'Key': 'TransactionCompletedDateTime', 'Value': '20240131131533'}
                    ]
                }
            }
        }
        
        # Handle callback
        handler = MPesaCallbackHandler()
        result = handler.handle_b2c_callback(callback_data)
        
        # Verify transaction status updated
        transaction.refresh_from_db()
        self.assertEqual(transaction.status, 'completed')
        self.assertEqual(transaction.tx_hash, 'TXN-789')


class TransactionReconciliationTests(TestCase):
    """Test transaction reconciliation service"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            phone_number='254708374149',
            ethereum_address='0x123456789'
        )
        self.portfolio = Portfolio.objects.create(user=self.user)
        self.service = TransactionReconciliationService()
    
    def test_reconcile_pending_deposits(self):
        """Test reconciliation of pending deposits"""
        # Create old pending deposit
        old_time = timezone.now() - timedelta(hours=25)
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='pending',
            payment_method='mpesa',
            mpesa_checkout_id='WEB20240131-ABC123'
        )
        # Manually set created_at to old time
        transaction.created_at = old_time
        transaction.save()
        
        # Mock successful query via patch
        from unittest.mock import patch, MagicMock
        with patch.object(self.service.mpesa_service, 'query_payment_status') as mock_query:
            mock_query.return_value = {'success': True}
            
            # Run reconciliation
            result = self.service.reconcile_pending_deposits(hours=24)
            
            # Verify reconciliation occurred
            self.assertEqual(result['reconciled_count'], 1)
            
            # Verify transaction updated
            transaction.refresh_from_db()
            self.assertEqual(transaction.status, 'completed')
    
    def test_verify_transaction_completion(self):
        """Test transaction completion verification"""
        # Create completed transaction
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='completed',
            payment_method='mpesa'
        )
        
        # Verify completion
        is_complete = self.service.verify_transaction_completion(transaction.id)
        self.assertTrue(is_complete)
        
        # Create pending transaction
        pending = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('500.00'),
            asset='KES',
            status='pending',
            payment_method='mpesa'
        )
        
        # Verify pending
        is_complete = self.service.verify_transaction_completion(pending.id)
        self.assertFalse(is_complete)


class SettlementServiceTests(TestCase):
    """Test settlement and reconciliation service"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            ethereum_address='0x123456789'
        )
        self.portfolio = Portfolio.objects.create(user=self.user)
        self.service = SettlementService()
    
    def test_daily_settlement(self):
        """Test daily settlement report generation"""
        # Create various transactions
        today = date.today()
        start_time = timezone.make_aware(datetime.combine(today, datetime.min.time()))
        
        # Deposit
        Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='completed',
            payment_method='mpesa',
            created_at=start_time + timedelta(hours=1)
        )
        
        # Yield
        Transaction.objects.create(
            user=self.user,
            transaction_type='yield',
            amount=Decimal('50.00'),
            asset='KES',
            status='completed',
            payment_method='crypto',
            created_at=start_time + timedelta(hours=2)
        )
        
        # Get settlement
        settlement = self.service.get_daily_settlement(today)
        
        # Verify report
        self.assertEqual(settlement['deposits']['total'], 1000.00)
        self.assertEqual(settlement['yields']['total'], 50.00)
        self.assertEqual(settlement['net_flow'], 1050.00)
    
    def test_period_settlement(self):
        """Test period settlement report"""
        start_date = date.today() - timedelta(days=5)
        end_date = date.today()
        
        # Create transactions across dates
        for i in range(5):
            tx_date = start_date + timedelta(days=i)
            start_time = timezone.make_aware(
                datetime.combine(tx_date, datetime.min.time())
            )
            
            Transaction.objects.create(
                user=self.user,
                transaction_type='deposit',
                amount=Decimal('100.00'),
                asset='KES',
                status='completed',
                payment_method='mpesa',
                created_at=start_time
            )
        
        # Get period settlement
        settlement = self.service.get_period_settlement(start_date, end_date)
        
        # Verify period summary
        self.assertEqual(settlement['summary']['total_deposits'], 500.00)
        self.assertEqual(len(settlement['daily_breakdown']), 6)  # 6 days
    
    def test_balance_reconciliation(self):
        """Test balance reconciliation"""
        # Create transactions
        Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='completed',
            payment_method='mpesa'
        )
        
        Transaction.objects.create(
            user=self.user,
            transaction_type='withdraw',
            amount=Decimal('200.00'),
            asset='ETH',
            status='completed',
            payment_method='crypto'
        )
        
        # Set portfolio balance correctly
        self.portfolio.current_balance = Decimal('800.00')
        self.portfolio.save()
        
        # Run reconciliation
        result = self.service.reconcile_balances()
        
        # Verify reconciliation passed
        self.assertEqual(result['reconciled'], 1)
        self.assertEqual(result['issue_count'], 0)


class MPesaCallbackAPITests(APITestCase):
    """Test M-Pesa callback API endpoints"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            ethereum_address='0x123456789'
        )
        self.portfolio = Portfolio.objects.create(user=self.user)
        self.client = Client()
    
    def test_callback_endpoint_success(self):
        """Test callback endpoint accepts data"""
        # Create transaction
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='processing',
            payment_method='mpesa',
            mpesa_checkout_id='WEB20240131-ABC123'
        )
        
        # Send callback
        callback_data = {
            'Body': {
                'stkCallback': {
                    'MerchantRequestID': 'merchant-123',
                    'CheckoutRequestID': 'WEB20240131-ABC123',
                    'ResultCode': 0,
                    'ResultDesc': 'The service request has been processed successfully.',
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'Amount', 'Value': 1000.00},
                            {'Name': 'MpesaReceiptNumber', 'Value': 'NLJ7RT61SV'},
                            {'Name': 'TransactionDate', 'Value': 20240131131521},
                            {'Name': 'PhoneNumber', 'Value': 254708374149}
                        ]
                    }
                }
            }
        }
        
        response = self.client.post(
            '/api/mpesa/callback/',
            data=json.dumps(callback_data),
            content_type='application/json'
        )
        
        # Verify endpoint accepts callback
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify transaction was updated
        transaction.refresh_from_db()
        self.assertEqual(transaction.status, 'completed')
    
    def test_transaction_status_check(self):
        """Test manual transaction status check endpoint"""
        # Create transaction
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='KES',
            status='completed',
            payment_method='mpesa'
        )
        
        # Get token
        from rest_framework.authtoken.models import Token
        token = Token.objects.create(user=self.user)
        
        # Check transaction status
        response = self.client.post(
            '/api/transaction-status/',
            {'transaction_id': str(transaction.transaction_id)},
            format='json',
            HTTP_AUTHORIZATION=f'Token {token.key}'
        )
        
        # Verify response
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['status'], 'completed')


class RealtimePublisherTests(TestCase):
    """Test realtime event publisher"""

    def test_publish_transaction_update(self):
        from unittest.mock import patch
        from app.services.realtime import publish_transaction_update
        
        class DummyTransaction:
            id = 1
            transaction_id = 'abc'
            user_id = 1
            transaction_type = 'deposit'
            status = 'completed'
            amount = 1000
            asset = 'KES'
            payment_method = 'mpesa'
            updated_at = timezone.now()

        from unittest.mock import AsyncMock, ANY

        with patch('app.services.realtime.get_channel_layer') as get_layer:
            mock_layer = get_layer.return_value
            mock_layer.group_send = AsyncMock()
            publish_transaction_update(DummyTransaction())

            mock_layer.group_send.assert_awaited_once()
            called_group, called_payload = mock_layer.group_send.call_args[0]
            self.assertEqual(called_group, 'realtime_transactions_1')
            self.assertEqual(called_payload['type'], 'transaction_update')
            self.assertEqual(called_payload['data']['event'], 'transaction_updated')

    def test_publish_alert_created(self):
        from unittest.mock import patch
        from app.services.realtime import publish_alert_created

        class DummyAlert:
            id = 1
            user_id = 1
            alert_type = 'deposit_success'
            severity = 'info'
            title = 'Test'
            message = 'done'
            created_at = timezone.now()

        from unittest.mock import AsyncMock, ANY

        with patch('app.services.realtime.get_channel_layer') as get_layer:
            mock_layer = get_layer.return_value
            mock_layer.group_send = AsyncMock()
            publish_alert_created(DummyAlert())

            mock_layer.group_send.assert_awaited_once()
            called_group, called_payload = mock_layer.group_send.call_args[0]
            self.assertEqual(called_group, 'realtime_alerts_1')
            self.assertEqual(called_payload['type'], 'alert_update')
            self.assertEqual(called_payload['data']['event'], 'alert_created')


class BridgeServiceTests(TestCase):
    """Test bridge service"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            ethereum_address='0x123456789'
        )

    def test_bridge_in(self):
        from app.services.bridge import BridgeService
        service = BridgeService()

        result = service.initiate_bridge_in('0x123456789', Decimal('1.0'), 'ETH')
        self.assertTrue(result['success'])
        self.assertIn('transaction_id', result)

        # Check transaction created
        transaction = Transaction.objects.filter(
            user=self.user,
            transaction_type='bridge_in'
        ).first()
        self.assertIsNotNone(transaction)
        self.assertEqual(transaction.status, 'completed')

    def test_bridge_out(self):
        from app.services.bridge import BridgeService
        service = BridgeService()

        result = service.initiate_bridge_out('0x123456789', Decimal('1.0'), 'ETH')
        self.assertTrue(result['success'])

        transaction = Transaction.objects.filter(
            user=self.user,
            transaction_type='bridge_out'
        ).first()
        self.assertIsNotNone(transaction)
        self.assertEqual(transaction.status, 'completed')
