import pytest
from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta

from app.models import (
    UserProfile, Portfolio, Strategy, PortfolioStrategy,
    Transaction, Alert, YieldAccrual,
    AYCStaking, GovernanceProposal, GovernanceVote, TokenomicsStats,
    ProtocolMetrics, UserAnalytics, AnalyticsSnapshot
)


class UserProfileModelTest(TestCase):
    """Test UserProfile model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_user_profile_creation(self):
        """Test creating a user profile"""
        profile = UserProfile.objects.create(
            user=self.user,
            phone_number='+254712345678',
            country='KE',
            ethereum_address='0x742d35Cc6634C0532925a3b844Bc454e4438f44e'
        )

        self.assertEqual(profile.user, self.user)
        self.assertEqual(profile.phone_number, '+254712345678')
        self.assertEqual(profile.country, 'KE')
        self.assertEqual(profile.ethereum_address, '0x742d35Cc6634C0532925a3b844Bc454e4438f44e')
        self.assertFalse(profile.kyc_verified)
        self.assertEqual(profile.risk_preference, 'balanced')

    def test_user_profile_str(self):
        """Test string representation"""
        profile = UserProfile.objects.create(
            user=self.user,
            ethereum_address='0x742d35Cc6634C0532925a3b844Bc454e4438f44e'
        )
        self.assertEqual(str(profile), f"{self.user.email} - 0x742d...44e")


class PortfolioModelTest(TestCase):
    """Test Portfolio model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_portfolio_creation(self):
        """Test creating a portfolio"""
        portfolio = Portfolio.objects.create(
            user=self.user,
            total_value=Decimal('10000.50'),
            available_balance=Decimal('9500.25'),
            locked_balance=Decimal('500.25')
        )

        self.assertEqual(portfolio.user, self.user)
        self.assertEqual(portfolio.total_value, Decimal('10000.50'))
        self.assertEqual(portfolio.available_balance, Decimal('9500.25'))
        self.assertEqual(portfolio.locked_balance, Decimal('500.25'))
        self.assertIsNotNone(portfolio.created_at)

    def test_portfolio_str(self):
        """Test string representation"""
        portfolio = Portfolio.objects.create(
            user=self.user,
            total_value=Decimal('10000.00')
        )
        self.assertEqual(str(portfolio), f"{self.user.email} - $10000.00")


class TransactionModelTest(TestCase):
    """Test Transaction model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_transaction_creation(self):
        """Test creating a transaction"""
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            asset='ETH',
            status='completed',
            payment_method='crypto',
            tx_hash='0x1234567890abcdef'
        )

        self.assertEqual(transaction.user, self.user)
        self.assertEqual(transaction.transaction_type, 'deposit')
        self.assertEqual(transaction.amount, Decimal('1000.00'))
        self.assertEqual(transaction.asset, 'ETH')
        self.assertEqual(transaction.status, 'completed')
        self.assertEqual(transaction.tx_hash, '0x1234567890abcdef')
        self.assertIsNotNone(transaction.transaction_id)

    def test_transaction_str(self):
        """Test string representation"""
        transaction = Transaction.objects.create(
            user=self.user,
            transaction_type='deposit',
            amount=Decimal('1000.00')
        )
        self.assertIn('deposit', str(transaction))
        self.assertIn('1000.00', str(transaction))


class AYCStakingModelTest(TestCase):
    """Test AYCStaking model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_staking_creation(self):
        """Test creating a staking record"""
        staking = AYCStaking.objects.create(
            user=self.user,
            amount=Decimal('5000.00'),
            duration_days=30,
            apy=Decimal('15.0'),
            status='active'
        )

        self.assertEqual(staking.user, self.user)
        self.assertEqual(staking.amount, Decimal('5000.00'))
        self.assertEqual(staking.duration_days, 30)
        self.assertEqual(staking.apy, Decimal('15.0'))
        self.assertEqual(staking.status, 'active')
        self.assertIsNotNone(staking.staked_at)

    def test_staking_rewards_calculation(self):
        """Test staking rewards calculation"""
        staking = AYCStaking.objects.create(
            user=self.user,
            amount=Decimal('1000.00'),
            duration_days=365,
            apy=Decimal('15.0')
        )

        # Calculate expected rewards: 1000 * 0.15 = 150
        expected_rewards = Decimal('150.00')
        self.assertEqual(staking.expected_rewards, expected_rewards)

    def test_staking_str(self):
        """Test string representation"""
        staking = AYCStaking.objects.create(
            user=self.user,
            amount=Decimal('5000.00')
        )
        self.assertIn('5000.00', str(staking))
        self.assertIn('AYC', str(staking))


class GovernanceProposalModelTest(TestCase):
    """Test GovernanceProposal model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_proposal_creation(self):
        """Test creating a governance proposal"""
        proposal = GovernanceProposal.objects.create(
            proposal_id='PROP-001',
            proposer=self.user,
            title='Increase Staking Rewards',
            description='Proposal to increase staking APY from 15% to 18%',
            status='active',
            voting_starts_at=timezone.now(),
            voting_ends_at=timezone.now() + timedelta(days=7)
        )

        self.assertEqual(proposal.proposal_id, 'PROP-001')
        self.assertEqual(proposal.proposer, self.user)
        self.assertEqual(proposal.title, 'Increase Staking Rewards')
        self.assertEqual(proposal.status, 'active')
        self.assertEqual(proposal.for_votes, 0)
        self.assertEqual(proposal.against_votes, 0)

    def test_proposal_str(self):
        """Test string representation"""
        proposal = GovernanceProposal.objects.create(
            proposal_id='PROP-001',
            proposer=self.user,
            title='Test Proposal'
        )
        self.assertEqual(str(proposal), 'PROP-001: Test Proposal')


class GovernanceVoteModelTest(TestCase):
    """Test GovernanceVote model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.proposal = GovernanceProposal.objects.create(
            proposal_id='PROP-001',
            proposer=self.user,
            title='Test Proposal'
        )

    def test_vote_creation(self):
        """Test creating a governance vote"""
        vote = GovernanceVote.objects.create(
            proposal=self.proposal,
            voter=self.user,
            vote_choice='for',
            voting_power=Decimal('1000.00')
        )

        self.assertEqual(vote.proposal, self.proposal)
        self.assertEqual(vote.voter, self.user)
        self.assertEqual(vote.vote_choice, 'for')
        self.assertEqual(vote.voting_power, Decimal('1000.00'))

    def test_vote_str(self):
        """Test string representation"""
        vote = GovernanceVote.objects.create(
            proposal=self.proposal,
            voter=self.user,
            vote_choice='for'
        )
        self.assertIn('for', str(vote))
        self.assertIn('PROP-001', str(vote))


class TokenomicsStatsModelTest(TestCase):
    """Test TokenomicsStats model"""

    def test_stats_creation(self):
        """Test creating tokenomics stats"""
        stats = TokenomicsStats.objects.create(
            date=timezone.now().date(),
            total_supply=Decimal('1000000000.00000000'),
            circulating_supply=Decimal('200000000.00000000'),
            total_staked=Decimal('50000000.00000000'),
            staking_ratio=Decimal('25.00'),
            active_proposals=5,
            daily_revenue=Decimal('10000.00000000'),
            total_tokens_burned=Decimal('1000000.00000000')
        )

        self.assertEqual(stats.total_supply, Decimal('1000000000.00000000'))
        self.assertEqual(stats.circulating_supply, Decimal('200000000.00000000'))
        self.assertEqual(stats.total_staked, Decimal('50000000.00000000'))
        self.assertEqual(stats.staking_ratio, Decimal('25.00'))
        self.assertEqual(stats.active_proposals, 5)

    def test_stats_str(self):
        """Test string representation"""
        stats = TokenomicsStats.objects.create(
            date=timezone.now().date(),
            total_supply=Decimal('1000000000.00000000')
        )
        expected_date = timezone.now().date().isoformat()
        self.assertIn(expected_date, str(stats))


class ProtocolMetricsModelTest(TestCase):
    """Test ProtocolMetrics model"""

    def test_protocol_metrics_creation(self):
        """Test creating protocol metrics"""
        metrics = ProtocolMetrics.objects.create(
            protocol_id='lido',
            protocol_name='Lido',
            apy=Decimal('3.5'),
            tvl=Decimal('15300000000.00'),
            risk_score=Decimal('15.0'),
            risk_level='Low'
        )

        self.assertEqual(metrics.protocol_id, 'lido')
        self.assertEqual(metrics.protocol_name, 'Lido')
        self.assertEqual(metrics.apy, Decimal('3.5'))
        self.assertEqual(metrics.tvl, Decimal('15300000000.00'))
        self.assertEqual(metrics.risk_score, Decimal('15.0'))
        self.assertEqual(metrics.risk_level, 'Low')

    def test_protocol_metrics_str(self):
        """Test string representation"""
        metrics = ProtocolMetrics.objects.create(
            protocol_id='lido',
            protocol_name='Lido',
            apy=Decimal('3.5')
        )
        self.assertEqual(str(metrics), 'Lido - APY: 3.5%')


class UserAnalyticsModelTest(TestCase):
    """Test UserAnalytics model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_user_analytics_creation(self):
        """Test creating user analytics"""
        analytics = UserAnalytics.objects.create(
            user=self.user,
            total_yield_earned=Decimal('1250.50'),
            total_roi_percent=Decimal('25.5'),
            average_apy=Decimal('18.5'),
            portfolio_value=Decimal('10000.00'),
            portfolio_risk_score=Decimal('35.0'),
            allocation_breakdown={'staking': 40.0, 'lending': 60.0}
        )

        self.assertEqual(analytics.user, self.user)
        self.assertEqual(analytics.total_yield_earned, Decimal('1250.50'))
        self.assertEqual(analytics.total_roi_percent, Decimal('25.5'))
        self.assertEqual(analytics.average_apy, Decimal('18.5'))
        self.assertEqual(analytics.portfolio_value, Decimal('10000.00'))
        self.assertEqual(analytics.portfolio_risk_score, Decimal('35.0'))
        self.assertEqual(analytics.allocation_breakdown, {'staking': 40.0, 'lending': 60.0})

    def test_user_analytics_str(self):
        """Test string representation"""
        analytics = UserAnalytics.objects.create(
            user=self.user,
            portfolio_value=Decimal('10000.00')
        )
        self.assertEqual(str(analytics), f"{self.user.email} - Portfolio: $10000.00")