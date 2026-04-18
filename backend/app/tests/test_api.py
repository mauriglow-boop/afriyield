import json
from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone

from app.models import (
    UserProfile, Portfolio, Transaction,
    AYCStaking, GovernanceProposal, GovernanceVote, TokenomicsStats
)


class AuthenticationAPITest(APITestCase):
    """Test authentication API endpoints"""

    def test_user_registration(self):
        """Test user registration"""
        url = reverse('register')
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpass123',
            'phone_number': '+254712345678',
            'country': 'KE',
            'ethereum_address': '0x742d35Cc6634C0532925a3b844Bc454e4438f44e'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertIn('user', response.data)

    def test_user_login(self):
        """Test user login"""
        # First register user
        User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        url = reverse('register')
        data = {
            'username': 'testuser',
            'password': 'testpass123'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)


class PortfolioAPITest(APITestCase):
    """Test portfolio API endpoints"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_portfolio(self):
        """Test getting user portfolio"""
        # Create portfolio
        Portfolio.objects.create(
            user=self.user,
            total_value=Decimal('10000.00'),
            available_balance=Decimal('9500.00'),
            locked_balance=Decimal('500.00')
        )

        url = reverse('portfolio')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(response.data['total_value']), Decimal('10000.00'))
        self.assertEqual(Decimal(response.data['available_balance']), Decimal('9500.00'))

    def test_update_portfolio(self):
        """Test updating portfolio"""
        portfolio = Portfolio.objects.create(
            user=self.user,
            total_value=Decimal('10000.00')
        )

        url = reverse('portfolio')
        data = {
            'total_value': '15000.00',
            'available_balance': '14000.00',
            'locked_balance': '1000.00'
        }

        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        portfolio.refresh_from_db()
        self.assertEqual(portfolio.total_value, Decimal('15000.00'))


class TransactionAPITest(APITestCase):
    """Test transaction API endpoints"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_transactions(self):
        """Test getting user transactions"""
        # Create transactions
        Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='ETH',
            status='completed'
        )
        Transaction.objects.create(
            user=self.user,
            transaction_type='withdraw',
            amount=Decimal('500.00'),
            asset='ETH',
            status='completed'
        )

        url = reverse('transactions')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['transactions']), 2)

    def test_create_deposit(self):
        """Test creating a deposit transaction"""
        url = reverse('deposit')
        data = {
            'amount': '1000.00',
            'asset': 'ETH',
            'payment_method': 'crypto'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check transaction was created
        transaction = Transaction.objects.filter(user=self.user).first()
        self.assertIsNotNone(transaction)
        self.assertEqual(transaction.transaction_type, 'deposit')
        self.assertEqual(transaction.amount, Decimal('1000.00'))

    def test_create_withdrawal(self):
        """Test creating a withdrawal transaction"""
        # Create portfolio with balance
        Portfolio.objects.create(
            user=self.user,
            total_value=Decimal('2000.00'),
            available_balance=Decimal('2000.00')
        )

        url = reverse('withdraw')
        data = {
            'amount': '500.00',
            'asset': 'ETH',
            'payment_method': 'crypto'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check transaction was created
        transaction = Transaction.objects.filter(
            user=self.user,
            transaction_type='withdraw'
        ).first()
        self.assertIsNotNone(transaction)
        self.assertEqual(transaction.amount, Decimal('500.00'))


class AYCStakingAPITest(APITestCase):
    """Test AYC staking API endpoints"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_staking_info(self):
        """Test getting staking information"""
        url = reverse('staking')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('staking_info', response.data)

    def test_create_stake(self):
        """Test creating a staking position"""
        url = reverse('staking')
        data = {
            'amount': '5000.00',
            'duration_days': 30
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check staking record was created
        staking = AYCStaking.objects.filter(user=self.user).first()
        self.assertIsNotNone(staking)
        self.assertEqual(staking.amount, Decimal('5000.00'))
        self.assertEqual(staking.duration_days, 30)
        self.assertEqual(staking.status, 'active')

    def test_unstake(self):
        """Test unstaking tokens"""
        # Create staking record
        staking = AYCStaking.objects.create(
            user=self.user,
            amount=Decimal('5000.00'),
            duration_days=30,
            status='active'
        )

        url = reverse('staking')
        data = {
            'staking_id': staking.id,
            'amount': '2500.00'
        }

        response = self.client.delete(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        staking.refresh_from_db()
        self.assertEqual(staking.amount, Decimal('2500.00'))


class GovernanceAPITest(APITestCase):
    """Test governance API endpoints"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_proposals(self):
        """Test getting governance proposals"""
        # Create proposal
        GovernanceProposal.objects.create(
            proposal_id='PROP-001',
            proposer=self.user,
            title='Test Proposal',
            description='A test governance proposal',
            status='active'
        )

        url = reverse('governance')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['title'], 'Test Proposal')

    def test_create_proposal(self):
        """Test creating a governance proposal"""
        url = reverse('governance')
        data = {
            'title': 'New Staking Rewards',
            'description': 'Proposal to increase staking APY to 18%'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Check proposal was created
        proposal = GovernanceProposal.objects.filter(proposer=self.user).first()
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.title, 'New Staking Rewards')
        self.assertEqual(proposal.status, 'pending')

    def test_cast_vote(self):
        """Test casting a vote on a proposal"""
        # Create proposal
        proposal = GovernanceProposal.objects.create(
            proposal_id='PROP-001',
            proposer=self.user,
            title='Test Proposal',
            status='active',
            voting_starts_at=timezone.now(),
            voting_ends_at=timezone.now() + timedelta(days=7)
        )

        url = reverse('governance_vote', kwargs={'proposal_id': 'PROP-001'})
        data = {
            'vote_choice': 'for'
        }

        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check vote was recorded
        vote = GovernanceVote.objects.filter(
            proposal=proposal,
            voter=self.user
        ).first()
        self.assertIsNotNone(vote)
        self.assertEqual(vote.vote_choice, 'for')


class TokenomicsStatsAPITest(APITestCase):
    """Test tokenomics stats API endpoints"""

    def test_get_tokenomics_stats(self):
        """Test getting tokenomics statistics"""
        # Create stats
        TokenomicsStats.objects.create(
            date=timezone.now().date(),
            total_supply=Decimal('1000000000.00000000'),
            circulating_supply=Decimal('200000000.00000000'),
            total_staked=Decimal('50000000.00000000'),
            staking_ratio=Decimal('25.00'),
            active_proposals=3,
            daily_revenue=Decimal('5000.00000000'),
            total_tokens_burned=Decimal('1000000.00000000')
        )

        url = reverse('tokenomics_stats')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(response.data['total_supply']), Decimal('1000000000.00000000'))
        self.assertEqual(Decimal(response.data['circulating_supply']), Decimal('200000000.00000000'))
        self.assertEqual(response.data['active_proposals'], 3)

    def test_get_tokenomics_stats_no_data(self):
        """Test getting tokenomics stats when no data exists"""
        url = reverse('tokenomics_stats')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_supply'], '1000000000.00000000')  # Default values
        self.assertEqual(response.data['active_proposals'], 0)


class AnalyticsAPITest(APITestCase):
    """Test analytics API endpoints"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_protocols_analytics(self):
        """Test getting protocol analytics"""
        url = reverse('protocols_analytics')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('protocols', response.data)
        self.assertIn('last_updated', response.data)

    def test_get_user_analytics(self):
        """Test getting user analytics"""
        # Create portfolio and transactions for analytics
        portfolio = Portfolio.objects.create(
            user=self.user,
            total_value=Decimal('10000.00')
        )

        Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('5000.00'),
            status='completed'
        )
        Transaction.objects.create(
            user=self.user,
            transaction_type='yield',
            amount=Decimal('250.00'),
            status='completed'
        )

        url = reverse('user_analytics')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('portfolio_analytics', response.data)
        self.assertIn('yield_history', response.data)

    def test_get_protocol_metrics(self):
        """Test getting individual protocol metrics"""
        url = reverse('protocol_metrics', kwargs={'protocol_id': 'lido'})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['protocol_id'], 'lido')
        self.assertIn('apy', response.data)
        self.assertIn('tvl', response.data)
        self.assertIn('risk_score', response.data)

    def test_get_risk_analytics(self):
        """Test getting risk analytics"""
        url = reverse('risk_analytics')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('portfolio_risk_score', response.data)
        self.assertIn('risk_breakdown', response.data)
        self.assertIn('recommendations', response.data)