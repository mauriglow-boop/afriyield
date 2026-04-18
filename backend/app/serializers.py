from rest_framework import serializers
from django.contrib.auth.models import User
from app.models import (
    UserProfile, Portfolio, Strategy, PortfolioStrategy,
    Transaction, PerformanceSnapshot, Alert
)


class UserSerializer(serializers.ModelSerializer):
    """Basic user serializer for registration and profile"""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class UserProfileSerializer(serializers.ModelSerializer):
    """Extended user profile serializer"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = UserProfile
        fields = [
            'id', 'user', 'phone_number', 'country',
            'kyc_verified', 'kyc_level', 'kyc_verified_at',
            'ethereum_address', 'is_address_verified', 'address_verified_at',
            'preferred_asset', 'risk_preference',
            'email_notifications', 'sms_notifications', 'two_factor_enabled',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class StrategySerializer(serializers.ModelSerializer):
    """Investment strategy serializer"""
    class Meta:
        model = Strategy
        fields = [
            'id', 'name', 'strategy_type', 'description',
            'current_apy', 'tvl', 'risk_level', 'sharpe_ratio',
            'contract_address', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PortfolioStrategySerializer(serializers.ModelSerializer):
    """Portfolio strategy allocation serializer"""
    strategy = StrategySerializer(read_only=True)
    strategy_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = PortfolioStrategy
        fields = [
            'id', 'strategy', 'strategy_id', 'allocation_percent',
            'invested_amount', 'earned_yield', 'started_at', 'updated_at'
        ]
        read_only_fields = ['id', 'started_at', 'updated_at']


class PerformanceSnapshotSerializer(serializers.ModelSerializer):
    """Daily performance snapshot serializer"""
    class Meta:
        model = PerformanceSnapshot
        fields = [
            'id', 'portfolio_value', 'yield_earned', 'apy',
            'allocation', 'risk_score', 'snapshot_date', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'snapshot_date']


class PortfolioSerializer(serializers.ModelSerializer):
    """User portfolio serializer"""
    user = UserSerializer(read_only=True)
    strategies = PortfolioStrategySerializer(many=True, read_only=True)
    snapshots = PerformanceSnapshotSerializer(many=True, read_only=True)
    roi_percent = serializers.SerializerMethodField()
    total_value = serializers.SerializerMethodField()
    
    class Meta:
        model = Portfolio
        fields = [
            'id', 'user', 'total_deposited', 'current_balance', 'total_yield_earned',
            'allocation_staking', 'allocation_lending', 'allocation_lp',
            'current_apy', 'average_apy', 'risk_level', 'portfolio_risk_score',
            'is_active', 'last_rebalance', 'roi_percent', 'total_value',
            'strategies', 'snapshots', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']
    
    def get_roi_percent(self, obj):
        return float(obj.roi_percent)
    
    def get_total_value(self, obj):
        return float(obj.total_value)


class TransactionSerializer(serializers.ModelSerializer):
    """Transaction serializer"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Transaction
        fields = [
            'transaction_id', 'user', 'transaction_type', 'amount', 'asset',
            'status', 'payment_method', 'tx_hash', 'block_number', 'gas_used',
            'mpesa_request_id', 'mpesa_checkout_id', 'metadata', 'error_message',
            'created_at', 'completed_at', 'updated_at'
        ]
        read_only_fields = [
            'transaction_id', 'user', 'tx_hash', 'block_number', 'gas_used',
            'created_at', 'completed_at', 'updated_at'
        ]


class AlertSerializer(serializers.ModelSerializer):
    """Alert serializer"""
    class Meta:
        model = Alert
        fields = [
            'id', 'alert_type', 'severity', 'title', 'message',
            'data', 'is_read', 'read_at', 'action_url',
            'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'created_at']


class DepositRequestSerializer(serializers.Serializer):
    """Validate deposit requests"""
    amount = serializers.DecimalField(max_digits=20, decimal_places=8, min_value=0.01, max_value=10000)
    asset = serializers.ChoiceField(choices=['ETH', 'USDT', 'USDC', 'KES'])
    payment_method = serializers.ChoiceField(choices=['crypto', 'mpesa', 'bank'])
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        # Additional security: prevent dust transactions
        if value < 0.01:
            raise serializers.ValidationError("Minimum deposit amount is 0.01")
        return value
    
    def validate(self, data):
        # Cross-field validation
        if data['payment_method'] == 'mpesa' and data['asset'] != 'KES':
            raise serializers.ValidationError("M-Pesa payments only support KES")
        if data['payment_method'] == 'crypto' and data['asset'] == 'KES':
            raise serializers.ValidationError("Crypto payments don't support KES")
        return data


class WithdrawRequestSerializer(serializers.Serializer):
    """Validate withdrawal requests"""
    amount = serializers.DecimalField(max_digits=20, decimal_places=8, min_value=0.01, max_value=10000)
    asset = serializers.ChoiceField(choices=['ETH', 'USDT', 'USDC', 'KES'])
    wallet_address = serializers.CharField(max_length=255)
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        # Additional security: prevent dust transactions
        if value < 0.01:
            raise serializers.ValidationError("Minimum withdrawal amount is 0.01")
        return value
    
    def validate_wallet_address(self, value):
        import re
        # Basic Ethereum address validation
        if not re.match(r'^0x[a-fA-F0-9]{40}$', value):
            raise serializers.ValidationError("Invalid Ethereum address format")
        # Prevent zero address withdrawals
        if value.lower() == '0x0000000000000000000000000000000000000000':
            raise serializers.ValidationError("Cannot withdraw to zero address")
        return value


class RebalanceRequestSerializer(serializers.Serializer):
    """Validate rebalance requests"""
    allocation_staking = serializers.DecimalField(max_digits=3, decimal_places=2)


class BridgeRequestSerializer(serializers.Serializer):
    """Validate cross-chain bridge requests"""
    amount = serializers.DecimalField(max_digits=20, decimal_places=8, min_value=0.01, max_value=1000)
    asset = serializers.ChoiceField(choices=['ETH', 'USDT', 'USDC', 'AYC'])
    direction = serializers.ChoiceField(choices=['in', 'out'])

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        # Bridge-specific limits
        if value < 0.1:
            raise serializers.ValidationError("Minimum bridge amount is 0.1")
        return value
    allocation_lending = serializers.DecimalField(max_digits=3, decimal_places=2)
    allocation_lp = serializers.DecimalField(max_digits=3, decimal_places=2)
    
    def validate(self, data):
        total = (data['allocation_staking'] + data['allocation_lending'] + 
                data['allocation_lp'])
        if abs(total - 100) > 0.01:  # Allow for floating point errors
            raise serializers.ValidationError("Allocations must sum to 100%")


class TransferRequestSerializer(serializers.Serializer):
    """Validate token transfer requests"""
    to_address = serializers.CharField(max_length=42, min_length=42)
    amount = serializers.DecimalField(max_digits=20, decimal_places=8, min_value=0.00000001)
    token_symbol = serializers.ChoiceField(choices=['ETH', 'USDC', 'USDT', 'AYC', 'WBTC'])
    gas_limit = serializers.IntegerField(required=False, default=21000)

    def validate_to_address(self, value):
        if not value.startswith('0x'):
            raise serializers.ValidationError("Invalid Ethereum address format")
        if len(value) != 42:
            raise serializers.ValidationError("Ethereum address must be 42 characters long")
        return value

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        return value


class ContractInteractionSerializer(serializers.Serializer):
    """Validate smart contract interaction requests"""
    contract_address = serializers.CharField(max_length=42, min_length=42)
    method_name = serializers.CharField(max_length=100)
    params = serializers.JSONField()
    value = serializers.DecimalField(max_digits=20, decimal_places=18, required=False, default=0)

    def validate_contract_address(self, value):
        if not value.startswith('0x'):
            raise serializers.ValidationError("Invalid contract address format")
        if len(value) != 42:
            raise serializers.ValidationError("Contract address must be 42 characters long")
        return value


class NFTSerializer(serializers.Serializer):
    """NFT data serializer"""
    token_id = serializers.CharField(max_length=100)
    contract_address = serializers.CharField(max_length=42)
    name = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False)
    image_url = serializers.URLField(required=False)
    attributes = serializers.JSONField(required=False)


class DeFiProtocolSerializer(serializers.Serializer):
    """DeFi protocol interaction serializer"""
    protocol_id = serializers.ChoiceField(choices=['uniswap', 'aave', 'compound', 'curve'])
    action = serializers.ChoiceField(choices=['deposit', 'withdraw', 'swap', 'stake', 'unstake'])
    amount = serializers.DecimalField(max_digits=20, decimal_places=8, min_value=0.00000001)
    token_in = serializers.CharField(max_length=10)
    token_out = serializers.CharField(max_length=10, required=False)
    slippage = serializers.DecimalField(max_digits=3, decimal_places=2, required=False, default=0.5)

    def validate_slippage(self, value):
        if value < 0.1 or value > 50:
            raise serializers.ValidationError("Slippage must be between 0.1% and 50%")
        return value
        return data


class PerformanceAnalyticsSerializer(serializers.Serializer):
    """Analytics data for portfolio performance"""
    total_value = serializers.DecimalField(max_digits=20, decimal_places=8)
    total_deposited = serializers.DecimalField(max_digits=20, decimal_places=8)
    total_yield = serializers.DecimalField(max_digits=20, decimal_places=8)
    roi_percent = serializers.DecimalField(max_digits=5, decimal_places=2)
    current_apy = serializers.DecimalField(max_digits=5, decimal_places=2)
    
    # Time-based metrics
    daily_yield = serializers.DecimalField(max_digits=20, decimal_places=8)
    weekly_yield = serializers.DecimalField(max_digits=20, decimal_places=8)
    monthly_yield = serializers.DecimalField(max_digits=20, decimal_places=8)
    
    # Risk metrics
    risk_score = serializers.DecimalField(max_digits=3, decimal_places=2)
    allocation = serializers.JSONField()
    
    # Recent snapshots
    last_30_days = PerformanceSnapshotSerializer(many=True)
