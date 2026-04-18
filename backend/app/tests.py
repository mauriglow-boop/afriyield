import pytest
from decimal import Decimal
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework.authtoken.models import Token

from app.models import (
    UserProfile, Portfolio, Strategy, Transaction,
    PerformanceSnapshot, Alert
)


class UserAuthenticationTests(APITestCase):
    """Test user registration and authentication"""
    
    def setUp(self):
        self.client = APIClient()
    
    def test_user_registration(self):
        """Test successful user registration"""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpass123',
            'ethereum_address': '0x742d35Cc6634C0532925a3b844Bc9e7595f4bEb'
        }
        
        response = self.client.post('/api/auth/register/', data, format='json')
        
        self.assertEqual(response.status_code, 201)
        self.assertIn('token', response.data)
        self.assertEqual(User.objects.count(), 1)
        self.assertTrue(UserProfile.objects.filter(
            ethereum_address=data['ethereum_address']
        ).exists())
    
    def test_user_registration_duplicate_username(self):
        """Test registration with duplicate username"""
        User.objects.create_user(
            username='testuser',
            email='old@example.com',
            password='pass123'
        )
        
        data = {
            'username': 'testuser',
            'email': 'new@example.com',
            'password': 'testpass123',
            'ethereum_address': '0x742d35Cc6634C0532925a3b844Bc9e7595f4bEb'
        }
        
        response = self.client.post('/api/auth/register/', data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('already exists', response.data['error'].lower())
    
    def test_user_registration_missing_fields(self):
        """Test registration with missing required fields"""
        data = {
            'username': 'testuser',
            'email': 'test@example.com'
        }
        
        response = self.client.post('/api/auth/register/', data, format='json')
        self.assertEqual(response.status_code, 400)


class UserProfileTests(APITestCase):
    """Test user profile management"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            ethereum_address='0x742d35Cc6634C0532925a3b844Bc9e7595f4bEb',
            country='KE'
        )
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
    
    def test_get_profile(self):
        """Test retrieving user profile"""
        response = self.client.get('/api/profile/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['country'], 'KE')
        self.assertEqual(response.data['ethereum_address'], 
                        '0x742d35Cc6634C0532925a3b844Bc9e7595f4bEb')
    
    def test_update_profile(self):
        """Test updating user profile"""
        data = {
            'phone_number': '+254712345678',
            'kyc_level': 1,
            'risk_preference': 'aggressive'
        }
        
        response = self.client.patch('/api/profile/', data, format='json')
        
        self.assertEqual(response.status_code, 200)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.phone_number, '+254712345678')
        self.assertEqual(self.profile.kyc_level, 1)


class PortfolioTests(APITestCase):
    """Test portfolio management"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.portfolio = Portfolio.objects.create(user=self.user)
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
    
    def test_get_portfolio(self):
        """Test retrieving user portfolio"""
        response = self.client.get('/api/portfolio/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_deposited'], '0.00000000')
        self.assertEqual(response.data['current_balance'], '0.00000000')
    
    def test_rebalance_portfolio(self):
        """Test portfolio rebalancing"""
        self.portfolio.current_balance = Decimal('100')
        self.portfolio.save()
        
        data = {
            'allocation_staking': 50,
            'allocation_lending': 30,
            'allocation_lp': 20
        }
        
        response = self.client.patch('/api/portfolio/', data, format='json')
        
        self.assertEqual(response.status_code, 200)
        self.portfolio.refresh_from_db()
        self.assertEqual(self.portfolio.allocation_staking, Decimal('50'))
        self.assertEqual(self.portfolio.allocation_lending, Decimal('30'))
        self.assertEqual(self.portfolio.allocation_lp, Decimal('20'))


class DepositTests(APITestCase):
    """Test deposit functionality"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            ethereum_address='0x742d35Cc6634C0532925a3b844Bc9e7595f4bEb'
        )
        self.portfolio = Portfolio.objects.create(user=self.user)
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
    
    def test_deposit_crypto(self):
        """Test cryptocurrency deposit"""
        data = {
            'amount': '10.5',
            'asset': 'ETH',
            'payment_method': 'crypto'
        }
        
        response = self.client.post('/api/deposit/', data, format='json')
        
        self.assertEqual(response.status_code, 201)
        self.assertIn('transaction_id', response.data)
        self.assertEqual(response.data['status'], 'pending')
        
        # Verify transaction was created
        self.assertEqual(Transaction.objects.count(), 1)
        transaction = Transaction.objects.first()
        self.assertEqual(transaction.amount, Decimal('10.5'))
    
    def test_deposit_invalid_amount(self):
        """Test deposit with invalid amount"""
        data = {
            'amount': '0',
            'asset': 'ETH',
            'payment_method': 'crypto'
        }
        
        response = self.client.post('/api/deposit/', data, format='json')
        self.assertEqual(response.status_code, 400)


class WithdrawTests(APITestCase):
    """Test withdrawal functionality"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.portfolio = Portfolio.objects.create(
            user=self.user,
            current_balance=Decimal('100'),
            total_yield_earned=Decimal('10')
        )
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
    
    def test_withdraw_success(self):
        """Test successful withdrawal"""
        data = {
            'amount': '50',
            'asset': 'ETH',
            'wallet_address': '0x742d35Cc6634C0532925a3b844Bc9e7595f4bEb'
        }
        
        response = self.client.post('/api/withdraw/', data, format='json')
        
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Transaction.objects.count(), 1)
        transaction = Transaction.objects.first()
        self.assertEqual(transaction.transaction_type, 'withdraw')
    
    def test_withdraw_insufficient_balance(self):
        """Test withdrawal with insufficient balance"""
        data = {
            'amount': '200',
            'asset': 'ETH',
            'wallet_address': '0x742d35Cc6634C0532925a3b844Bc9e7595f4bEb'
        }
        
        response = self.client.post('/api/withdraw/', data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('Insufficient balance', response.data['error'])


class TransactionHistoryTests(APITestCase):
    """Test transaction history"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create various transactions
        for i in range(5):
            Transaction.objects.create(
                user=self.user,
                transaction_type='deposit',
                amount=Decimal('10'),
                asset='ETH',
                status='completed'
            )
        
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
    
    def test_get_transaction_history(self):
        """Test retrieving transaction history"""
        response = self.client.get('/api/transactions/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 5)
        self.assertEqual(len(response.data['results']), 5)
    
    def test_filter_by_type(self):
        """Test filtering transactions by type"""
        response = self.client.get('/api/transactions/?type=deposit')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 5)
    
    def test_pagination(self):
        """Test transaction pagination"""
        response = self.client.get('/api/transactions/?page=1&page_size=2')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 2)


class AlertTests(APITestCase):
    """Test alert system"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create alerts
        Alert.objects.create(
            user=self.user,
            alert_type='high_yield',
            severity='info',
            title='High Yield Available',
            message='A new high yield opportunity is available'
        )
        
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
    
    def test_get_alerts(self):
        """Test retrieving alerts"""
        response = self.client.get('/api/alerts/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
    
    def test_mark_alert_read(self):
        """Test marking alert as read"""
        alert = Alert.objects.first()
        
        response = self.client.patch(f'/api/alerts/{alert.id}/')
        
        self.assertEqual(response.status_code, 200)
        alert.refresh_from_db()
        self.assertTrue(alert.is_read)


class AnalyticsTests(APITestCase):
    """Test portfolio analytics"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.portfolio = Portfolio.objects.create(
            user=self.user,
            total_deposited=Decimal('1000'),
            current_balance=Decimal('1000'),
            total_yield_earned=Decimal('50')
        )
        
        self.token = Token.objects.create(user=self.user)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)
    
    def test_get_analytics(self):
        """Test retrieving analytics"""
        response = self.client.get('/api/analytics/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_value'], '1050.00000000')
        self.assertEqual(response.data['roi_percent'], '5.00')
