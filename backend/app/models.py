from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
import uuid


class UserProfile(models.Model):
    """Extended user profile with blockchain and KYC info"""
    COUNTRY_CHOICES = [
        ('KE', 'Kenya'),
        ('UG', 'Uganda'),
        ('TZ', 'Tanzania'),
        ('RW', 'Rwanda'),
        ('ET', 'Ethiopia'),
        ('NG', 'Nigeria'),
        ('ZA', 'South Africa'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=2, choices=COUNTRY_CHOICES, default='KE')
    
    # KYC Status
    kyc_verified = models.BooleanField(default=False)
    kyc_level = models.IntegerField(default=0)  # 0: None, 1: Basic, 2: Enhanced, 3: Full
    kyc_document_id = models.CharField(max_length=255, blank=True)
    kyc_verified_at = models.DateTimeField(null=True, blank=True)
    
    # Blockchain wallet
    ethereum_address = models.CharField(max_length=255, unique=True, db_index=True, blank=True, null=True)
    initia_address = models.CharField(max_length=255, unique=True, db_index=True, blank=True, null=True)
    is_address_verified = models.BooleanField(default=False)
    address_verified_at = models.DateTimeField(null=True, blank=True)
    
    # Preferences
    preferred_asset = models.CharField(max_length=10, default='ETH')
    risk_preference = models.CharField(max_length=20, default='balanced')  # conservative, balanced, aggressive
    
    # Account settings
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=False)
    two_factor_enabled = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
    
    def __str__(self):
        return f"{self.user.email} Profile"


class Portfolio(models.Model):
    """User portfolio tracking deposits and yield"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='portfolio')
    
    # Deposits and balances
    total_deposited = models.DecimalField(max_digits=20, decimal_places=8, default=Decimal('0'))
    current_balance = models.DecimalField(max_digits=20, decimal_places=8, default=Decimal('0'))
    total_yield_earned = models.DecimalField(max_digits=20, decimal_places=8, default=Decimal('0'))
    
    # Allocation
    allocation_staking = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('60.00'))
    allocation_lending = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('30.00'))
    allocation_lp = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('10.00'))
    
    # APY tracking
    current_apy = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    average_apy = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    
    # Risk
    risk_level = models.CharField(max_length=20, default='balanced')
    portfolio_risk_score = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal('0'))
    
    # Status
    is_active = models.BooleanField(default=True)
    last_rebalance = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Portfolio'
        verbose_name_plural = 'Portfolios'
    
    def __str__(self):
        return f"{self.user.email} Portfolio"
    
    @property
    def roi_percent(self):
        """Calculate return on investment percentage"""
        if self.total_deposited == 0:
            return Decimal('0')
        return (self.total_yield_earned / self.total_deposited) * Decimal('100')
    
    @property
    def total_value(self):
        """Total value: deposited + earned yield"""
        return self.current_balance + self.total_yield_earned


class Strategy(models.Model):
    """Investment strategies available"""
    STRATEGY_TYPES = [
        ('staking', 'Staking Strategy'),
        ('lending', 'Lending Strategy'),
        ('lp', 'LP Strategy'),
        ('mixed', 'Mixed Strategy'),
    ]
    
    name = models.CharField(max_length=255)
    strategy_type = models.CharField(max_length=50, choices=STRATEGY_TYPES)
    description = models.TextField()
    
    # Performance metrics
    current_apy = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    tvl = models.DecimalField(max_digits=30, decimal_places=8, default=Decimal('0'))
    
    # Risk metrics
    risk_level = models.CharField(max_length=20, default='medium')
    sharpe_ratio = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('1'))
    
    # Smart contract reference
    contract_address = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Strategy'
        verbose_name_plural = 'Strategies'
    
    def __str__(self):
        return self.name


class PortfolioStrategy(models.Model):
    """Junction table for users' chosen strategies"""
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='strategies')
    strategy = models.ForeignKey(Strategy, on_delete=models.CASCADE)
    allocation_percent = models.DecimalField(max_digits=3, decimal_places=2)
    
    invested_amount = models.DecimalField(max_digits=20, decimal_places=8, default=Decimal('0'))
    earned_yield = models.DecimalField(max_digits=20, decimal_places=8, default=Decimal('0'))
    
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('portfolio', 'strategy')
    
    def __str__(self):
        return f"{self.portfolio} - {self.strategy}"


class Transaction(models.Model):
    """Track all user transactions"""
    TRANSACTION_TYPES = [
        ('deposit', 'Deposit'),
        ('withdraw', 'Withdrawal'),
        ('yield', 'Yield Distribution'),
        ('fee', 'Fee'),
        ('rebalance', 'Rebalance'),
        ('bridge_in', 'Bridge In'),
        ('bridge_out', 'Bridge Out'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    PAYMENT_METHODS = [
        ('crypto', 'Cryptocurrency'),
        ('mpesa', 'M-Pesa'),
        ('bank', 'Bank Transfer'),
    ]
    
    transaction_id = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    
    # Transaction details
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    asset = models.CharField(max_length=20, default='ETH')
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='crypto')
    
    # Blockchain references
    tx_hash = models.CharField(max_length=255, blank=True, null=True, db_index=True)
    block_number = models.BigIntegerField(null=True, blank=True)
    gas_used = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    
    # M-Pesa specific
    mpesa_request_id = models.CharField(max_length=255, blank=True, null=True)
    mpesa_checkout_id = models.CharField(max_length=255, blank=True, null=True)
    mpesa_receipt_number = models.CharField(max_length=255, blank=True, null=True)    
    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['tx_hash']),
        ]
    
    def __str__(self):
        return f"{self.transaction_id} - {self.transaction_type}"


class PerformanceSnapshot(models.Model):
    """Daily snapshots of portfolio performance"""
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='snapshots')
    
    # Values at time of snapshot
    portfolio_value = models.DecimalField(max_digits=20, decimal_places=8)
    yield_earned = models.DecimalField(max_digits=20, decimal_places=8)
    apy = models.DecimalField(max_digits=5, decimal_places=2)
    
    # Allocation at time
    allocation = models.JSONField(default=dict)
    
    # Risk at time
    risk_score = models.DecimalField(max_digits=3, decimal_places=2)
    
    snapshot_date = models.DateField(auto_now_add=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-snapshot_date']
        unique_together = ('portfolio', 'snapshot_date')
    
    def __str__(self):
        return f"{self.portfolio} - {self.snapshot_date}"


class Alert(models.Model):
    """System alerts for users"""
    ALERT_TYPES = [
        ('high_yield', 'High Yield Opportunity'),
        ('risk_warning', 'Risk Warning'),
        ('liquidation_risk', 'Liquidation Risk'),
        ('withdrawal_ready', 'Withdrawal Ready'),
        ('rebalance_recommended', 'Rebalance Recommended'),
        ('apy_update', 'APY Update'),
        ('system_maintenance', 'System Maintenance'),
    ]
    
    SEVERITY_LEVELS = [
        ('info', 'Information'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    alert_type = models.CharField(max_length=50, choices=ALERT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS, default='info')
    
    title = models.CharField(max_length=255)
    message = models.TextField()
    
    data = models.JSONField(default=dict, blank=True)  # Additional context data
    
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    action_url = models.CharField(max_length=500, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.title}"




class YieldAccrual(models.Model):
    """Track yield accumulation over time"""
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    apy = models.DecimalField(max_digits=5, decimal_places=2)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.portfolio.user.email} - {self.amount} yield"


# Phase 9: Tokenomics Models

class AYCStaking(models.Model):
    """AYC token staking records"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ayc_stakes')
    amount = models.DecimalField(max_digits=20, decimal_places=8)  # AYC amount staked
    staked_at = models.DateTimeField(auto_now_add=True)
    last_reward_claim = models.DateTimeField(auto_now_add=True)

    # Calculated fields
    @property
    def staking_duration_days(self):
        return (timezone.now() - self.staked_at).days

    @property
    def estimated_daily_reward(self):
        """15% APY daily reward calculation"""
        base_apy = Decimal('0.15')
        return (self.amount * base_apy) / Decimal('365')

    class Meta:
        ordering = ['-staked_at']

    def __str__(self):
        return f"{self.user.email} - {self.amount} AYC staked"


class GovernanceProposal(models.Model):
    """Governance proposals"""
    PROPOSAL_STATUS = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('succeeded', 'Succeeded'),
        ('defeated', 'Defeated'),
        ('executed', 'Executed'),
    ]

    proposal_id = models.CharField(max_length=100, unique=True)
    proposer = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=PROPOSAL_STATUS, default='pending')

    # Voting data
    for_votes = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    against_votes = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    total_votes = models.DecimalField(max_digits=20, decimal_places=8, default=0)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    voting_starts_at = models.DateTimeField()
    voting_ends_at = models.DateTimeField()
    executed_at = models.DateTimeField(null=True, blank=True)

    # Execution data
    execution_data = models.JSONField(default=dict, blank=True)  # Contract calls to execute

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Proposal {self.proposal_id}: {self.title}"


class GovernanceVote(models.Model):
    """Individual votes on proposals"""
    VOTE_CHOICES = [
        ('for', 'For'),
        ('against', 'Against'),
    ]

    proposal = models.ForeignKey(GovernanceProposal, on_delete=models.CASCADE, related_name='votes')
    voter = models.ForeignKey(User, on_delete=models.CASCADE)
    vote_choice = models.CharField(max_length=10, choices=VOTE_CHOICES)
    voting_power = models.DecimalField(max_digits=20, decimal_places=8)  # AYC balance at vote time
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('proposal', 'voter')

    def __str__(self):
        return f"{self.voter.email} vote on {self.proposal.title}"


class TokenomicsStats(models.Model):
    """Daily tokenomics statistics"""
    date = models.DateField(unique=True, db_index=True)

    # AYC token metrics
    total_supply = models.DecimalField(max_digits=20, decimal_places=8)
    circulating_supply = models.DecimalField(max_digits=20, decimal_places=8)
    market_cap = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)

    # Staking metrics
    total_staked = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    staking_ratio = models.DecimalField(max_digits=5, decimal_places=4, default=0)  # Percentage

    # Governance metrics
    active_proposals = models.PositiveIntegerField(default=0)
    total_proposals = models.PositiveIntegerField(default=0)

    # Revenue metrics
    daily_revenue = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    cumulative_revenue = models.DecimalField(max_digits=20, decimal_places=8, default=0)

    # Buyback & burn metrics
    tokens_burned_today = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    total_tokens_burned = models.DecimalField(max_digits=20, decimal_places=8, default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"Tokenomics stats for {self.date}"


class ProtocolMetrics(models.Model):
    """Store metrics for DeFi protocols"""
    PROTOCOL_CHOICES = [
        ('lido', 'Lido'),
        ('aave', 'Aave'),
        ('uniswap', 'Uniswap'),
        ('compound', 'Compound'),
        ('curve', 'Curve'),
        ('yearn', 'Yearn'),
        ('balancer', 'Balancer'),
        ('afri_yield', 'AfriYield'),
    ]

    protocol_id = models.CharField(max_length=50, choices=PROTOCOL_CHOICES, unique=True)
    protocol_name = models.CharField(max_length=100)

    # Performance metrics
    apy = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    tvl = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)  # Total Value Locked

    # Risk metrics
    risk_score = models.DecimalField(max_digits=5, decimal_places=2, default=50)  # 0-100 scale
    risk_level = models.CharField(max_length=20, default='Medium')  # Low, Medium, High, Very High

    # Additional data
    metadata = models.JSONField(default=dict, blank=True)  # Store additional protocol data

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Protocol Metric'
        verbose_name_plural = 'Protocol Metrics'
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.protocol_name} - APY: {self.apy}%"


class UserAnalytics(models.Model):
    """Store user-specific analytics data"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='analytics')

    # Portfolio performance
    total_yield_earned = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    total_roi_percent = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    average_apy = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    portfolio_value = models.DecimalField(max_digits=20, decimal_places=8, default=0)

    # Risk metrics
    portfolio_risk_score = models.DecimalField(max_digits=5, decimal_places=2, default=50)

    # Allocation breakdown (stored as JSON)
    allocation_breakdown = models.JSONField(default=dict, blank=True)

    # Historical data
    yield_history_30d = models.JSONField(default=list, blank=True)  # Last 30 days yield data
    performance_history = models.JSONField(default=list, blank=True)  # Historical performance

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Analytics'
        verbose_name_plural = 'User Analytics'

    def __str__(self):
        return f"{self.user.email} - Portfolio: ${self.portfolio_value}"


class AnalyticsSnapshot(models.Model):
    """Periodic snapshots of analytics data for historical tracking"""
    SNAPSHOT_TYPES = [
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
    ]

    snapshot_type = models.CharField(max_length=20, choices=SNAPSHOT_TYPES)
    snapshot_date = models.DateField()

    # Global metrics
    total_tvl = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    total_users = models.PositiveIntegerField(default=0)
    total_transactions = models.PositiveIntegerField(default=0)

    # Protocol comparison data
    protocols_data = models.JSONField(default=dict, blank=True)

    # System-wide yield metrics
    average_apy = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    total_yield_distributed = models.DecimalField(max_digits=20, decimal_places=8, default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('snapshot_type', 'snapshot_date')
        ordering = ['-snapshot_date']

    def __str__(self):
        return f"{self.snapshot_type} snapshot - {self.snapshot_date}"
