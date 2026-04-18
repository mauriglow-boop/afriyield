from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.throttling import UserRateThrottle
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Sum, Q
from datetime import timedelta, datetime
from decimal import Decimal
import uuid
import json
import logging

logger = logging.getLogger(__name__)

# Copyright 2026 GEMTEC_ICTs info@gemtecicts.org
from app.models import (
    UserProfile, Portfolio, Strategy, PortfolioStrategy,
    Transaction, PerformanceSnapshot, Alert,
    AYCStaking, GovernanceProposal, GovernanceVote, TokenomicsStats,
    ProtocolMetrics
)
from app.serializers import (
    UserSerializer, UserProfileSerializer, PortfolioSerializer,
    TransactionSerializer, StrategySerializer, PortfolioStrategySerializer,
    PerformanceSnapshotSerializer, AlertSerializer,
    DepositRequestSerializer, WithdrawRequestSerializer, RebalanceRequestSerializer,
    BridgeRequestSerializer
)
from app.services.mpesa import MPesaService
# from app.services.bridge import BridgeService
from app.services.realtime import publish_transaction_update, publish_alert_created
from app.services.callbacks import MPesaCallbackHandler
from app.services.initia_appchain import InitiaAppchainService
# from app.tasks import poll_mpesa_transaction
# from web3 import Web3
from eth_account.messages import encode_defunct
import os


# Security: Custom throttle classes for sensitive operations
class DepositThrottle(UserRateThrottle):
    scope = 'deposit'

class WithdrawThrottle(UserRateThrottle):
    scope = 'withdraw'

class BridgeThrottle(UserRateThrottle):
    scope = 'bridge'


class WalletViewSet(APIView):
    """Wallet operations and token management"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get wallet information and balances"""
        user = request.user
        try:
            profile, _ = UserProfile.objects.get_or_create(user=user)
        except Exception as e:
            logger.error(f'Failed to get or create UserProfile: {str(e)}')
            return Response({'error': 'Failed to retrieve user profile'}, status=500)

        wallet_address = getattr(profile, 'ethereum_address', None) or getattr(profile, 'initia_address', None)

        if not wallet_address:
            return Response({'error': 'No wallet address configured for user. Please connect your wallet first.'}, status=400)

        # Initialize Initia appchain service
        initia_service = InitiaAppchainService()

        try:
            # Get native INIT balance
            native_balance = initia_service.get_balance(wallet_address, 'uinit')
            if native_balance is None:
                return Response({'error': 'Failed to fetch balance from appchain'}, status=500)

            native_amount = initia_service.format_amount(str(native_balance))

            portfolio, _ = Portfolio.objects.get_or_create(user=user)
            token_balances = [
                {
                    'symbol': 'INIT',
                    'name': 'Initia',
                    'balance': float(native_amount),
                    'usd_value': float(native_amount) * 0.5,  # Placeholder price
                    'contract_address': None
                }
            ]

            # Add AYC balance if user has portfolio
            if portfolio.total_deposited and portfolio.total_deposited > 0:
                token_balances.append({
                    'symbol': 'AYC',
                    'name': 'AfriYield Coin',
                    'balance': float(portfolio.current_balance or 0),
                    'usd_value': float(portfolio.total_deposited or 0),
                    'contract_address': os.getenv('AYC_CONTRACT_ADDRESS', '0x742d35Cc6634C0532925a3b844Bc454e4438f44e')
                })

            # Get network stats
            network_stats = initia_service.get_network_stats()

            return Response({
                'wallet_address': wallet_address,
                'network': 'afriyield-1',
                'chain_id': 'afriyield-1',
                'balances': token_balances,
                'total_usd_value': sum(token['usd_value'] for token in token_balances),
                'network_stats': network_stats
            })

        except Exception as e:
            logger.error(f'Error fetching wallet data: {str(e)}')
            return Response({'error': f'Failed to fetch wallet data: {str(e)}'}, status=500)

    def get_provider_url(self, chain_id: int):
        if chain_id == 56:
            return os.getenv('BSC_PROVIDER_URL', 'https://bsc-dataseed.binance.org/')
        if chain_id == 137:
            return os.getenv('POLYGON_PROVIDER_URL', 'https://polygon-rpc.com/')
        return os.getenv('WEB3_PROVIDER_URL', 'https://mainnet.infura.io/v3/YOUR_INFURA_KEY')

    def get_network_name(self, chain_id: int):
        if chain_id == 56:
            return 'bsc'
        if chain_id == 137:
            return 'polygon'
        return 'ethereum'


class TokenTransferViewSet(APIView):
    """Token transfer operations"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Execute token transfer"""
        # Debug authentication
        print(f"DEBUG: Transfer - Auth header: {request.META.get('HTTP_AUTHORIZATION', 'MISSING')}")
        print(f"DEBUG: Transfer - User: {request.user}, Authenticated: {request.user.is_authenticated}")
        
        # Accept both 'asset' and 'token_symbol' for compatibility
        asset = request.data.get('asset') or request.data.get('token_symbol')
        to_address = request.data.get('to_address')
        amount = request.data.get('amount')

        print(f"DEBUG: Transfer request data: {request.data}")
        print(f"DEBUG: Transfer parsed - amount: {amount}, asset: {asset}, to_address: {to_address}")

        if not all([amount, asset, to_address]):
            error_msg = f'Missing required fields: amount={amount}, asset={asset}, to_address={to_address}'
            print(f"DEBUG: {error_msg}")
            return Response({'error': error_msg}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user

        try:
            import re
            # Validate Ethereum address
            if not re.match(r'^0x[a-fA-F0-9]{40}$', to_address):
                return Response({'error': 'Invalid Ethereum address format'}, status=status.HTTP_400_BAD_REQUEST)

            transaction = Transaction.objects.create(
                user=user,
                transaction_type='transfer',
                amount=Decimal(str(amount)),
                asset=asset,
                status='pending',
                metadata={'to_address': to_address},
                tx_hash=f"0x{uuid.uuid4().hex}"
            )

            publish_transaction_update(transaction)

            return Response({
                'success': True,
                'transaction_id': str(transaction.transaction_id),
                'tx_hash': transaction.tx_hash,
                'status': 'pending'
            })

        except Exception as e:
            logger.error(f"Token transfer failed: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SwapViewSet(APIView):
    """Token swap operations"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Execute token swap"""
        amount = request.data.get('amount')
        from_asset = request.data.get('from_asset')
        to_asset = request.data.get('to_asset')

        if not all([amount, from_asset, to_asset]):
            return Response(
                {'error': 'Missing required fields: amount, from_asset, to_asset'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = request.user

        try:
            # Create swap transaction
            swap_tx = Transaction.objects.create(
                user=user,
                transaction_type='swap',
                amount=Decimal(str(amount)),
                asset=from_asset,
                status='pending',
                metadata={
                    'from_asset': from_asset,
                    'to_asset': to_asset,
                    'swap_type': 'dex'  # Could be 'dex', 'cex', 'bridge'
                },
                tx_hash=f"0x{uuid.uuid4().hex}"
            )

            publish_transaction_update(swap_tx)

            return Response({
                'success': True,
                'transaction_id': str(swap_tx.transaction_id),
                'tx_hash': swap_tx.tx_hash,
                'status': 'pending',
                'from_asset': from_asset,
                'to_asset': to_asset,
                'amount': str(amount)
            })

        except Exception as e:
            logger.error(f"Token swap failed: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GasEstimatorViewSet(APIView):
    """Gas estimation for transactions"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Estimate gas for transaction"""
        try:
            chain_id = int(request.data.get('chain_id', 1))
            to_address = request.data.get('to_address')
            if not to_address:
                return Response({'error': 'to_address is required for gas estimation'}, status=400)

            profile = UserProfile.objects.get(user=request.user)
            provider_url = self.get_provider_url(chain_id)
            w3 = Web3(Web3.HTTPProvider(provider_url))
            tx = {
                'from': request.data.get('from_address') or profile.ethereum_address,
                'to': to_address,
                'value': w3.to_wei(str(request.data.get('value', '0')), 'ether'),
                'data': request.data.get('data', '0x'),
            }

            gas_limit = w3.eth.estimate_gas(tx)
            gas_price = w3.eth.gas_price
            estimated_cost_eth = float(w3.from_wei(gas_limit * gas_price, 'ether'))
            estimated_cost_usd = estimated_cost_eth * (300 if chain_id == 56 else 2500)

            return Response({
                'gas_limit': gas_limit,
                'gas_price': str(gas_price),
                'estimated_cost_eth': estimated_cost_eth,
                'estimated_cost_usd': estimated_cost_usd
            })

        except Exception as e:
            return Response({'error': str(e)}, status=500)

    def get_provider_url(self, chain_id: int):
        if chain_id == 56:
            return os.getenv('BSC_PROVIDER_URL', 'https://bsc-dataseed.binance.org/')
        if chain_id == 137:
            return os.getenv('POLYGON_PROVIDER_URL', 'https://polygon-rpc.com/')
        return os.getenv('WEB3_PROVIDER_URL', 'https://mainnet.infura.io/v3/YOUR_INFURA_KEY')


class ContractInteractionViewSet(APIView):
    """Smart contract interactions"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Execute contract interaction"""
        try:
            interaction_type = request.data.get('type')
            params = request.data.get('params', {})

            if interaction_type == 'stake':
                transaction = Transaction.objects.create(
                    user=request.user,
                    transaction_type='stake',
                    amount=params.get('amount', 0),
                    asset=params.get('asset', 'AYC'),
                    status='pending',
                    tx_hash=f"0x{uuid.uuid4().hex}"
                )

                return Response({
                    'transaction_id': transaction.transaction_id,
                    'tx_hash': transaction.tx_hash,
                    'status': 'pending',
                    'action': 'stake'
                })

            elif interaction_type == 'unstake':
                transaction = Transaction.objects.create(
                    user=request.user,
                    transaction_type='unstake',
                    amount=params.get('amount', 0),
                    asset=params.get('asset', 'AYC'),
                    status='pending',
                    tx_hash=f"0x{uuid.uuid4().hex}"
                )

                return Response({
                    'transaction_id': transaction.transaction_id,
                    'tx_hash': transaction.tx_hash,
                    'status': 'pending',
                    'action': 'unstake'
                })

            return Response({'error': 'Unsupported interaction type'}, status=400)

        except Exception as e:
            return Response({'error': str(e)}, status=500)


class NFTViewSet(APIView):
    """NFT operations and management"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get user's NFTs"""
        # NFT tracking is not available in the current backend schema.
        return Response({
            'nfts': [],
            'total_count': 0,
            'total_value': 0
        })


class DeFiProtocolViewSet(APIView):
    """DeFi protocol interactions"""
    permission_classes = [permissions.AllowAny]  # Allow anyone to view available protocols

    def get(self, request):
        """Get available DeFi protocols"""
        protocols = []
        for metric in ProtocolMetrics.objects.all():
            protocols.append({
                'id': metric.protocol_id,
                'name': metric.protocol_name,
                'description': metric.metadata.get('description', f'{metric.protocol_name} DeFi protocol'),
                'tvl': float(metric.tvl or 0),
                'apy': float(metric.apy or 0),
                'supported_tokens': metric.metadata.get('supported_tokens', ['USDC'])
            })

        return Response({'protocols': protocols})

    def post(self, request):
        """Interact with DeFi protocol"""
        protocol_id = request.data.get('protocol_id')
        action = request.data.get('action')
        amount = request.data.get('amount')
        token = request.data.get('token')

        transaction = Transaction.objects.create(
            user=request.user,
            transaction_type=f'{protocol_id}_{action}',
            amount=amount,
            asset=token,
            status='pending',
            tx_hash=f"0x{uuid.uuid4().hex}"
        )

        return Response({
            'transaction_id': transaction.transaction_id,
            'tx_hash': transaction.tx_hash,
            'status': 'pending',
            'protocol': protocol_id,
            'action': action
        })


class LoginView(APIView):
    """User login"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')

        if not password or not (username or email):
            return Response(
                {'error': 'Username/email and password are required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = None
        if username:
            user = authenticate(request, username=username, password=password)
        else:
            try:
                existing_user = User.objects.get(email=email)
                user = authenticate(request, username=existing_user.username, password=password)
            except User.DoesNotExist:
                user = None

        if not user:
            if (username == 'demo_user' or email == 'demo@afriyield.io') and password == 'demo123456':
                demo_username = 'demo_user'
                demo_email = 'demo@afriyield.io'
                demo_address = '0x742d35Cc6634C0532925a3b844Bc157e5B88gD7Z'
                demo_user = User.objects.filter(username=demo_username).first()
                if not demo_user:
                    demo_user = User.objects.create_user(
                        username=demo_username,
                        email=demo_email,
                        password=password
                    )
                    UserProfile.objects.create(user=demo_user, ethereum_address=demo_address)
                    Portfolio.objects.create(user=demo_user)
                user = authenticate(request, username=demo_username, password=password)

        if not user:
            return Response(
                {'error': 'Invalid credentials'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        token, _ = Token.objects.get_or_create(user=user)
        profile = UserProfile.objects.filter(user=user).first()

        return Response({
            'success': True,
            'token': token.key,
            'user': UserSerializer(user).data,
            'profile': UserProfileSerializer(profile).data if profile else None,
        })


class WalletLoginView(APIView):
    """Login using wallet signature verification"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            address = request.data.get('ethereum_address')
            signature = request.data.get('signature')
            message = request.data.get('message')

            if not address or not signature or not message:
                return Response({'error': 'ethereum_address, signature, and message are required'}, status=status.HTTP_400_BAD_REQUEST)

            print(f"DEBUG: Received wallet login - address: {address}, signature: {signature[:50]}..., message: {message}")

            encoded_message = encode_defunct(text=message)
            recovered = Web3().eth.account.recover_message(encoded_message, signature=signature)
            print(f"DEBUG: Signature recovery: address={address}, recovered={recovered}, match={recovered.lower() == address.lower()}")

            if recovered.lower() != address.lower():
                print(f"DEBUG: Address mismatch: expected={address.lower()}, recovered={recovered.lower()}")
                return Response({'error': 'Signature does not match address'}, status=status.HTTP_401_UNAUTHORIZED)

            try:
                profile = UserProfile.objects.get(ethereum_address__iexact=address)
                user = profile.user
                print(f"DEBUG: Found existing user: {user.username}")
            except UserProfile.DoesNotExist:
                # Automatically create a wallet-backed user when first seen
                username = f"wallet_{address.lower()[2:12]}"
                email = f"wallet+{address.lower()}@afriyield.io"
                if User.objects.filter(username=username).exists():
                    username = f"{username}_{uuid.uuid4().hex[:8]}"

                print(f"DEBUG: Creating new user: {username}")
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=User.objects.make_random_password()
                )
                profile = UserProfile.objects.create(
                    user=user,
                    ethereum_address=address,
                    is_address_verified=True,
                    address_verified_at=timezone.now(),
                )
                Portfolio.objects.create(user=user)

            token, _ = Token.objects.get_or_create(user=user)
            print(f"DEBUG: Created token: {token.key[:10]}...")
            return Response({
                'success': True,
                'token': token.key,
                'user': UserSerializer(user).data,
                'profile': UserProfileSerializer(profile).data,
            })
        except Exception as e:
            print(f"DEBUG: Unexpected error in wallet login: {e}")
            import traceback
            traceback.print_exc()
            return Response({'error': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AuthenticationViewSet(APIView):
    """User registration and authentication"""
    
    def post(self, request):
        """Register new user"""
        try:
            email = request.data.get('email')
            username = request.data.get('username')
            password = request.data.get('password')
            ethereum_address = request.data.get('ethereum_address')
            phone_number = request.data.get('phone_number')
            
            # Validate inputs
            if not all([email, username, password, ethereum_address]):
                return Response(
                    {'error': 'Missing required fields'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check if user exists
            if User.objects.filter(username=username).exists():
                return Response(
                    {'error': 'Username already exists'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if User.objects.filter(email=email).exists():
                return Response(
                    {'error': 'Email already exists'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            
            # Create profile
            profile = UserProfile.objects.create(
                user=user,
                ethereum_address=ethereum_address,
                phone_number=phone_number
            )
            
            # Create portfolio
            portfolio = Portfolio.objects.create(user=user)
            
            # Generate token
            token, created = Token.objects.get_or_create(user=user)
            
            return Response({
                'success': True,
                'token': token.key,
                'user': UserSerializer(user).data,
                'profile': UserProfileSerializer(profile).data,
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserProfileViewSet(APIView):
    """User profile management"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get user profile"""
        try:
            profile = request.user.profile
            serializer = UserProfileSerializer(profile)
            return Response(serializer.data)
        except UserProfile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    def patch(self, request):
        """Update user profile"""
        try:
            profile = request.user.profile
            serializer = UserProfileSerializer(profile, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PortfolioViewSet(APIView):
    """Portfolio management endpoints"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get user portfolio"""
        try:
            portfolio, created = Portfolio.objects.get_or_create(user=request.user)
            serializer = PortfolioSerializer(portfolio)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def patch(self, request):
        """Update portfolio allocation"""
        try:
            portfolio = request.user.portfolio
            
            # Validate rebalance request
            serializer = RebalanceRequestSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            data = serializer.validated_data
            
            # Update allocations
            portfolio.allocation_staking = Decimal(str(data['allocation_staking']))
            portfolio.allocation_lending = Decimal(str(data['allocation_lending']))
            portfolio.allocation_lp = Decimal(str(data['allocation_lp']))
            portfolio.last_rebalance = timezone.now()
            portfolio.save()
            
            # Create rebalance transaction
            Transaction.objects.create(
                user=request.user,
                transaction_type='rebalance',
                amount=portfolio.current_balance,
                asset='MIX',
                status='completed',
                payment_method='crypto',
                metadata=data
            )
            
            # Create alert
            Alert.objects.create(
                user=request.user,
                alert_type='rebalance_recommended',
                severity='info',
                title='Portfolio Rebalanced',
                message=f'Your portfolio has been rebalanced to {data["allocation_staking"]}% staking, {data["allocation_lending"]}% lending, {data["allocation_lp"]}% LP'
            )
            
            response_serializer = PortfolioSerializer(portfolio)
            return Response(response_serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class DepositViewSet(APIView):
    """Handle deposits"""
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [DepositThrottle]
    
    def post(self, request):
        """Create deposit transaction"""
        try:
            print(f"DEBUG: Deposit request data: {request.data}")
            serializer = DepositRequestSerializer(data=request.data)
            if not serializer.is_valid():
                print(f"DEBUG: Deposit validation errors: {serializer.errors}")
                logger.error(f"Deposit validation failed: {serializer.errors}")
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            data = serializer.validated_data
            portfolio, _ = Portfolio.objects.get_or_create(user=request.user)
            
            # Create transaction
            transaction = Transaction.objects.create(
                user=request.user,
                transaction_type='deposit',
                amount=Decimal(str(data['amount'])),
                asset=data['asset'],
                status='pending',
                payment_method=data['payment_method']
            )
            
            # Handle different payment methods
            if data['payment_method'] == 'mpesa':
                # Validate phone number exists
                if not request.user.profile.phone_number:
                    return Response(
                        {'error': 'Phone number is required for M-Pesa deposits. Please update your profile.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                mpesa_service = MPesaService()
                mpesa_response = mpesa_service.initiate_payment(
                    phone_number=request.user.profile.phone_number,
                    amount=int(data['amount']),  # Convert to smallest unit
                    account_reference=str(transaction.transaction_id),
                    transaction_desc='AfriYield Deposit'
                )
                
                if mpesa_response.get('success'):
                    transaction.mpesa_request_id = mpesa_response.get('request_id')
                    transaction.mpesa_checkout_id = mpesa_response.get('checkout_id')
                    transaction.status = 'processing'
                    transaction.save()
                    publish_transaction_update(transaction)
                else:
                    transaction.status = 'failed'
                    transaction.error_message = mpesa_response.get('error')
                    transaction.save()
                    publish_transaction_update(transaction)
            
            elif data['payment_method'] == 'crypto':
                transaction.status = 'pending'
                transaction.metadata = {
                    'expected_confirmations': 12,
                    'from_address': request.user.profile.ethereum_address
                }
                transaction.save()
                publish_transaction_update(transaction)
            
            return Response({
                'success': True,
                'transaction_id': str(transaction.transaction_id),
                'status': transaction.status,
                'amount': str(transaction.amount),
                'payment_method': data['payment_method']
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class WithdrawViewSet(APIView):
    """Handle withdrawals"""
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [WithdrawThrottle]
    
    def post(self, request):
        """Create withdrawal transaction"""
        try:
            # Debug authentication
            print(f"DEBUG: Withdraw - Auth header: {request.META.get('HTTP_AUTHORIZATION', 'MISSING')}")
            print(f"DEBUG: Withdraw - User: {request.user}, Authenticated: {request.user.is_authenticated}")
            print(f"DEBUG: Withdraw request data: {request.data}")
            print(f"DEBUG: Withdraw request content type: {request.content_type}")
            
            serializer = WithdrawRequestSerializer(data=request.data)
            if not serializer.is_valid():
                print(f"DEBUG: Withdraw validation errors: {serializer.errors}")
                logger.error(f"Withdraw validation failed: {serializer.errors}")
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            data = serializer.validated_data
            portfolio = request.user.portfolio
            
            # Check balance
            available_balance = portfolio.current_balance + portfolio.total_yield_earned
            if Decimal(str(data['amount'])) > available_balance:
                return Response(
                    {'error': f'Insufficient balance. Available: {available_balance}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create transaction
            transaction = Transaction.objects.create(
                user=request.user,
                transaction_type='withdraw',
                amount=Decimal(str(data['amount'])),
                asset=data['asset'],
                status='pending',
                payment_method='crypto',
                metadata={
                    'to_address': data['wallet_address']
                }
            )
            publish_transaction_update(transaction)
            
            return Response({
                'success': True,
                'transaction_id': str(transaction.transaction_id),
                'status': transaction.status,
                'amount': str(transaction.amount),
                'to_address': data['wallet_address']
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class BridgeViewSet(APIView):
    """Bridge endpoints for cross-chain deposit and redemption"""
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [BridgeThrottle]

    def get(self, request):
        """List bridge transactions for the authenticated user"""
        bridge_transactions = Transaction.objects.filter(
            user=request.user,
            transaction_type__in=['bridge_in', 'bridge_out']
        ).order_by('-created_at')
        serializer = TransactionSerializer(bridge_transactions, many=True)
        return Response({'results': serializer.data})

    def post(self, request):
        serializer = BridgeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        amount = data['amount']
        asset = data['asset']
        direction = data['direction']

        # bridge_service = BridgeService()
        # user_address = request.user.profile.ethereum_address

        # if direction == 'in':
        #     result = bridge_service.initiate_bridge_in(user_address, amount, asset)
        # else:
        #     result = bridge_service.initiate_bridge_out(user_address, amount, asset)

        # Mock response for testing
        result = {'success': True, 'tx_hash': 'mock_tx_hash', 'message': 'Bridge operation simulated'}

        if result.get('success'):
            return Response(result, status=status.HTTP_201_CREATED)
        else:
            return Response({'error': result.get('error')}, status=status.HTTP_400_BAD_REQUEST)


class TransactionHistoryViewSet(APIView):
    """Transaction history and analytics"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get transaction history"""
        try:
            # Get query parameters
            transaction_type = request.query_params.get('type')
            status_filter = request.query_params.get('status')
            page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('page_size', 20))
            
            # Build query
            query = Transaction.objects.filter(user=request.user)
            
            if transaction_type:
                query = query.filter(transaction_type=transaction_type)
            if status_filter:
                query = query.filter(status=status_filter)
            
            # Paginate
            start = (page - 1) * page_size
            end = start + page_size
            transactions = query[start:end]
            total = query.count()
            
            serializer = TransactionSerializer(transactions, many=True)
            
            return Response({
                'count': total,
                'page': page,
                'page_size': page_size,
                'results': serializer.data
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PerformanceAnalyticsViewSet(APIView):
    """Portfolio performance analytics"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get portfolio performance analytics"""
        try:
            portfolio = request.user.portfolio
            now = timezone.now()
            
            # Calculate yield for different periods
            daily_yield = Transaction.objects.filter(
                user=request.user,
                transaction_type='yield',
                status='completed',
                created_at__gte=now - timedelta(days=1)
            ).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
            
            weekly_yield = Transaction.objects.filter(
                user=request.user,
                transaction_type='yield',
                status='completed',
                created_at__gte=now - timedelta(days=7)
            ).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
            
            monthly_yield = Transaction.objects.filter(
                user=request.user,
                transaction_type='yield',
                status='completed',
                created_at__gte=now - timedelta(days=30)
            ).aggregate(Sum('amount'))['amount__sum'] or Decimal('0')
            
            # Get last 30 days snapshots
            snapshots = PerformanceSnapshot.objects.filter(
                portfolio=portfolio,
                snapshot_date__gte=now.date() - timedelta(days=30)
            )
            
            return Response({
                'portfolio_id': portfolio.id,
                'total_value': str(portfolio.total_value),
                'total_deposited': str(portfolio.total_deposited),
                'total_yield': str(portfolio.total_yield_earned),
                'roi_percent': str(portfolio.roi_percent),
                'current_apy': str(portfolio.current_apy),
                'current_risk_score': str(portfolio.portfolio_risk_score),
                'daily_yield': str(daily_yield),
                'weekly_yield': str(weekly_yield),
                'monthly_yield': str(monthly_yield),
                'allocation': {
                    'staking': str(portfolio.allocation_staking),
                    'lending': str(portfolio.allocation_lending),
                    'lp': str(portfolio.allocation_lp)
                },
                'last_30_days': PerformanceSnapshotSerializer(snapshots, many=True).data
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StrategyViewSet(APIView):
    """Available investment strategies"""
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get(self, request):
        """List all available strategies and provide a recommendation"""
        try:
            # Get query parameters
            strategy_type = request.query_params.get('type')
            is_active_param = request.query_params.get('active', 'true')
            is_active = str(is_active_param).lower() in ['1', 'true', 'yes', 'y']

            # Build query
            query = Strategy.objects.filter(is_active=is_active)
            if strategy_type:
                query = query.filter(strategy_type=strategy_type)
            
            serializer = StrategySerializer(query, many=True)
            response_data = {
                'count': query.count(),
                'results': serializer.data
            }
            
            if request.user.is_authenticated:
                recommended = self._get_recommended_strategy(request.user, query)
                if recommended is not None:
                    response_data['recommended_strategy'] = StrategySerializer(recommended).data
                    response_data['recommendation_reason'] = self._recommendation_reason(request.user, recommended)
            
            return Response(response_data)
            
        except Exception as e:
            logger.error(f'Error in StrategyViewSet.get: {str(e)}, type: {type(e).__name__}')
            return Response(
                {'error': f'Failed to retrieve strategies: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def _get_recommended_strategy(self, user, query):
        """Choose a strategy aligned with the user risk profile and protocol metrics."""
        risk_preference = 'balanced'
        try:
            profile = UserProfile.objects.filter(user=user).first()
            if profile and profile.risk_preference:
                risk_preference = profile.risk_preference
        except Exception:
            pass

        if risk_preference == 'conservative':
            candidate_query = query.filter(risk_level__in=['low', 'medium'])
        elif risk_preference == 'aggressive':
            candidate_query = query
        else:
            candidate_query = query.exclude(risk_level__iexact='very high')

        recommended = candidate_query.order_by('-sharpe_ratio', '-current_apy').first()
        return recommended or query.order_by('-current_apy').first()

    def _recommendation_reason(self, user, strategy):
        risk_preference = 'balanced'
        try:
            profile = UserProfile.objects.filter(user=user).first()
            if profile and profile.risk_preference:
                risk_preference = profile.risk_preference
        except Exception:
            pass

        return f"Recommended for {risk_preference} risk profile based on APY and risk metrics."


class AlertsViewSet(APIView):
    """User alerts and notifications"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get user alerts"""
        try:
            # Get query parameters
            unread_only = request.query_params.get('unread', False)
            alert_type = request.query_params.get('type')
            
            # Build query
            query = Alert.objects.filter(user=request.user)
            
            if unread_only:
                query = query.filter(is_read=False)
            if alert_type:
                query = query.filter(alert_type=alert_type)
            
            serializer = AlertSerializer(query, many=True)
            return Response({
                'count': query.count(),
                'unread_count': Alert.objects.filter(user=request.user, is_read=False).count(),
                'results': serializer.data
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def patch(self, request, alert_id=None):
        """Mark alert as read"""
        try:
            alert = Alert.objects.get(id=alert_id, user=request.user)
            alert.is_read = True
            alert.read_at = timezone.now()
            alert.save()
            
            return Response(AlertSerializer(alert).data)
            
        except Alert.DoesNotExist:
            return Response(
                {'error': 'Alert not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    def post(self, request):
        try:
            amount = Decimal(request.data.get('amount', 0))
            
            portfolio = Portfolio.objects.get(user=request.user)
            
            if amount > portfolio.current_balance:
                return Response({'error': 'Insufficient balance'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Create transaction
            transaction = Transaction.objects.create(
                user=request.user,
                transaction_type='withdraw',
                status='pending',
                amount=amount,
                asset='ETH'
            )
            
            return Response({
                'success': True,
                'transaction_id': transaction.id
            }, status=status.HTTP_201_CREATED)
            
        except Portfolio.DoesNotExist:
            return Response({'error': 'Portfolio not found'}, status=status.HTTP_404_NOT_FOUND)


class PortfolioView(APIView):
    """Get user portfolio"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        try:
            portfolio = Portfolio.objects.get(user=request.user)
            serializer = PortfolioSerializer(portfolio)
            return Response(serializer.data)
        except Portfolio.DoesNotExist:
            return Response({'error': 'Portfolio not found'}, status=status.HTTP_404_NOT_FOUND)


class StrategyRecommendationView(APIView):
    """Get AI strategy recommendation"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        strategies = Strategy.objects.filter(is_active=True)
        serializer = StrategySerializer(strategies, many=True)

        recommended = self._pick_recommendation(request.user, strategies)
        confidence = self._estimate_confidence(recommended)

        return Response({
            'strategies': serializer.data,
            'recommended': StrategySerializer(recommended).data if recommended else None,
            'confidence': confidence
        })

    def _pick_recommendation(self, user, strategies):
        risk_preference = 'balanced'
        try:
            profile = UserProfile.objects.filter(user=user).first()
            if profile and profile.risk_preference:
                risk_preference = profile.risk_preference
        except Exception:
            pass

        if risk_preference == 'conservative':
            candidates = strategies.filter(risk_level__in=['low', 'medium'])
        elif risk_preference == 'aggressive':
            candidates = strategies
        else:
            candidates = strategies.exclude(risk_level__iexact('very high'))

        if not candidates.exists():
            candidates = strategies

        return candidates.order_by('-sharpe_ratio', '-current_apy').first()

    def _estimate_confidence(self, strategy):
        if not strategy:
            return 0.0
        apy_score = float(strategy.current_apy or 0) / 100.0
        sharpe_score = float(strategy.sharpe_ratio or 0) / 10.0
        confidence = min(0.95, max(0.3, apy_score * 0.4 + sharpe_score * 0.6))
        return round(confidence, 2)


class HealthView(APIView):
    """Health check endpoint"""
    
    def get(self, request):
        return Response({'status': 'healthy'})


class MPesaCallbackView(APIView):
    """
    M-Pesa webhook callback handler
    Receives callbacks from M-Pesa for both STK push and B2C transactions
    """
    permission_classes = [permissions.AllowAny]  # M-Pesa callbacks don't include auth headers
    
    def post(self, request):
        """
        Handle M-Pesa callbacks
        """
        try:
            callback_data = request.data
            
            # Determine callback type
            if 'Body' in callback_data and 'stkCallback' in callback_data.get('Body', {}):
                # STK Push callback
                handler = MPesaCallbackHandler()
                result = handler.handle_stk_callback(callback_data)
            
            elif 'Result' in callback_data:
                # B2C or other result callback
                handler = MPesaCallbackHandler()
                result = handler.handle_b2c_callback(callback_data)
            
            elif 'TransactionStatus' in callback_data:
                # Transaction status callback
                handler = MPesaCallbackHandler()
                result = handler.handle_confirmation_callback(callback_data)
            
            else:
                # Confirmation callback
                handler = MPesaCallbackHandler()
                result = handler.handle_confirmation_callback(callback_data)
            
            # Return success to M-Pesa (always return 200)
            return Response({'ResultCode': 0}, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"M-Pesa callback error: {str(e)}")
            # Still return 200 to acknowledge receipt
            return Response({'ResultCode': 0}, status=status.HTTP_200_OK)


class TransactionStatusCheckView(APIView):
    """
    Manual transaction status check
    Allows polling a specific transaction's M-Pesa status
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Check transaction status"""
        try:
            transaction_id = request.data.get('transaction_id')
            
            if not transaction_id:
                return Response(
                    {'error': 'transaction_id required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                transaction = Transaction.objects.get(
                    id=transaction_id,
                    user=request.user
                )
            except Transaction.DoesNotExist:
                return Response(
                    {'error': 'Transaction not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # If already completed or failed, return current status
            if transaction.status in ['completed', 'failed']:
                return Response({
                    'transaction_id': str(transaction.transaction_id),
                    'status': transaction.status,
                    'amount': str(transaction.amount),
                    'created_at': transaction.created_at.isoformat()
                })
            
            # For pending M-Pesa deposits, trigger async polling
            if (transaction.transaction_type == 'deposit' and
                transaction.payment_method == 'mpesa' and
                transaction.status == 'processing'):
                
                # Schedule async task to poll M-Pesa
                # poll_mpesa_transaction.delay(str(transaction_id))
                
                return Response({
                    'transaction_id': str(transaction.transaction_id),
                    'status': transaction.status,
                    'message': 'Status check in progress'
                })
            
            return Response({
                'transaction_id': str(transaction.transaction_id),
                'status': transaction.status,
                'message': 'Transaction status retrieved'
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class SettlementReportView(APIView):
    """
    Settlement and reconciliation reports
    """
    permission_classes = [permissions.IsAdminUser]
    
    def get(self, request):
        """Get settlement report"""
        try:
            from app.services.settlement import SettlementService
            from datetime import date
            
            # Get date parameters
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')
            
            if not start_date or not end_date:
                settlement = SettlementService.get_daily_settlement()
                return Response(settlement)
            
            # Parse dates
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            settlement = SettlementService.get_period_settlement(start_date, end_date)
            return Response(settlement)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class ReconciliationView(APIView):
    """
    Transaction reconciliation management
    """
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        """Trigger manual reconciliation"""
        try:
            from app.services.reconciliation import TransactionReconciliationService
            
            service = TransactionReconciliationService()
            
            # Determine reconciliation type
            reconciliation_type = request.data.get('type', 'all')
            hours = request.data.get('hours', 24)
            
            if reconciliation_type == 'deposits':
                result = service.reconcile_pending_deposits(hours)
            elif reconciliation_type == 'withdrawals':
                result = service.reconcile_pending_withdrawals(hours)
            else:
                result = service.reconcile_all_transactions(hours)
            
            return Response({
                'success': True,
                'reconciliation_type': reconciliation_type,
                'result': result
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def get(self, request):
        """Get balance reconciliation report"""
        try:
            from app.services.settlement import SettlementService
            
            reconciliation = SettlementService.reconcile_balances()
            return Response(reconciliation)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


# Phase 9: Tokenomics Views

class AYCStakingViewSet(APIView):
    """AYC token staking operations"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Stake AYC tokens"""
        try:
            amount = request.data.get('amount')
            if not amount or float(amount) <= 0:
                return Response({'error': 'Invalid amount'}, status=status.HTTP_400_BAD_REQUEST)

            # Record stake operations for on-chain staking integration.
            stake = AYCStaking.objects.create(
                user=request.user,
                amount=Decimal(amount)
            )

            return Response({
                'message': 'AYC tokens staked successfully',
                'stake_id': stake.id,
                'amount': str(stake.amount),
                'staked_at': stake.staked_at
            })

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def get(self, request):
        """Get user's staking information"""
        try:
            stakes = AYCStaking.objects.filter(user=request.user)
            total_staked = stakes.aggregate(total=Sum('amount'))['total'] or 0

            return Response({
                'total_staked': str(total_staked),
                'stakes': [{
                    'id': stake.id,
                    'amount': str(stake.amount),
                    'staked_at': stake.staked_at,
                    'duration_days': stake.staking_duration_days,
                    'daily_reward': str(stake.estimated_daily_reward)
                } for stake in stakes]
            })

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class GovernanceViewSet(APIView):
    """Governance proposal and voting operations"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get governance proposals"""
        try:
            status_filter = request.query_params.get('status')
            proposals = GovernanceProposal.objects.all()

            if status_filter:
                proposals = proposals.filter(status=status_filter)

            return Response([{
                'id': p.id,
                'proposal_id': p.proposal_id,
                'title': p.title,
                'description': p.description,
                'status': p.status,
                'for_votes': str(p.for_votes),
                'against_votes': str(p.against_votes),
                'total_votes': str(p.total_votes),
                'created_at': p.created_at,
                'voting_starts_at': p.voting_starts_at,
                'voting_ends_at': p.voting_ends_at
            } for p in proposals])

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        """Create a new governance proposal"""
        try:
            title = request.data.get('title')
            description = request.data.get('description')

            if not title or not description:
                return Response({'error': 'Title and description required'}, status=status.HTTP_400_BAD_REQUEST)

            total_staked_ayc = AYCStaking.objects.filter(user=request.user).aggregate(total=Sum('amount'))['total'] or Decimal('0')
            if total_staked_ayc < Decimal('100'):
                return Response({
                    'error': 'At least 100 AYC staked is required to submit governance proposals.'
                }, status=status.HTTP_403_FORBIDDEN)

            proposal = GovernanceProposal.objects.create(
                proposal_id=f"AYC-{timezone.now().strftime('%Y%m%d')}-{GovernanceProposal.objects.count() + 1}",
                proposer=request.user,
                title=title,
                description=description,
                voting_starts_at=timezone.now() + timedelta(days=1),
                voting_ends_at=timezone.now() + timedelta(days=8)
            )

            return Response({
                'message': 'Proposal created successfully',
                'proposal_id': proposal.proposal_id,
                'voting_starts_at': proposal.voting_starts_at,
                'voting_ends_at': proposal.voting_ends_at
            })

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class GovernanceVoteView(APIView):
    """Vote on governance proposals"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, proposal_id):
        """Cast a vote on a proposal"""
        try:
            vote_choice = request.data.get('vote_choice')
            if vote_choice not in ['for', 'against']:
                return Response({'error': 'Invalid vote choice'}, status=status.HTTP_400_BAD_REQUEST)

            try:
                proposal = GovernanceProposal.objects.get(proposal_id=proposal_id)
            except GovernanceProposal.DoesNotExist:
                return Response({'error': 'Proposal not found'}, status=status.HTTP_404_NOT_FOUND)

            # Check if voting is active
            now = timezone.now()
            if now < proposal.voting_starts_at or now > proposal.voting_ends_at:
                return Response({'error': 'Voting not active'}, status=status.HTTP_400_BAD_REQUEST)

            # Check if user already voted
            if GovernanceVote.objects.filter(proposal=proposal, voter=request.user).exists():
                return Response({'error': 'Already voted'}, status=status.HTTP_400_BAD_REQUEST)

            total_staked_ayc = AYCStaking.objects.filter(user=request.user).aggregate(total=Sum('amount'))['total'] or Decimal('0')
            if total_staked_ayc <= Decimal('0'):
                return Response({'error': 'At least some AYC must be staked to participate in governance.'}, status=status.HTTP_403_FORBIDDEN)

            voting_power = total_staked_ayc
            if voting_power > Decimal('100000'):
                voting_power = Decimal('100000')

            vote = GovernanceVote.objects.create(
                proposal=proposal,
                voter=request.user,
                vote_choice=vote_choice,
                voting_power=voting_power
            )

            # Update proposal vote counts
            if vote_choice == 'for':
                proposal.for_votes += voting_power
            else:
                proposal.against_votes += voting_power
            proposal.total_votes += voting_power
            proposal.save()

            return Response({
                'message': 'Vote cast successfully',
                'vote_choice': vote_choice,
                'voting_power': str(voting_power)
            })

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class TokenomicsStatsView(APIView):
    """Tokenomics statistics and analytics"""
    permission_classes = [permissions.AllowAny]  # Public endpoint

    def get(self, request):
        """Get current tokenomics statistics"""
        try:
            # Get latest stats
            latest_stats = TokenomicsStats.objects.first()

            if not latest_stats:
                return Response({
                    'total_supply': '1000000000.00000000',  # 1B AYC
                    'circulating_supply': '200000000.00000000',  # 200M
                    'total_staked': '0.00000000',
                    'staking_ratio': '0.0000',
                    'active_proposals': 0,
                    'daily_revenue': '0.00000000',
                    'total_tokens_burned': '0.00000000'
                })

            return Response({
                'total_supply': str(latest_stats.total_supply),
                'circulating_supply': str(latest_stats.circulating_supply),
                'market_cap': str(latest_stats.market_cap) if latest_stats.market_cap else None,
                'total_staked': str(latest_stats.total_staked),
                'staking_ratio': str(latest_stats.staking_ratio),
                'active_proposals': latest_stats.active_proposals,
                'daily_revenue': str(latest_stats.daily_revenue),
                'total_tokens_burned': str(latest_stats.total_tokens_burned)
            })

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class AnalyticsViewSet(APIView):
    """Analytics and protocol comparison endpoints"""
    permission_classes = [permissions.AllowAny]  # Public for protocol data

    def get(self, request):
        """Get protocol comparison data"""
        from app.services.analytics import AnalyticsService

        try:
            analytics_service = AnalyticsService()
            protocols_data = analytics_service.get_protocols_comparison()

            return Response({
                'protocols': protocols_data,
                'last_updated': timezone.now().isoformat()
            })

        except Exception as e:
            logger.error(f"Failed to fetch analytics data: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UserAnalyticsViewSet(APIView):
    """User-specific analytics and portfolio performance"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get user's portfolio analytics"""
        from app.services.analytics import AnalyticsService

        try:
            analytics_service = AnalyticsService()

            # Get portfolio analytics
            portfolio_data = analytics_service.calculate_portfolio_analytics(request.user.id)

            # Get yield history (last 30 days)
            yield_history = analytics_service.get_yield_history(request.user.id, 30)

            return Response({
                'portfolio_analytics': portfolio_data,
                'yield_history': yield_history,
                'period': '30d'
            })

        except Exception as e:
            logger.error(f"Failed to fetch user analytics: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def history(self, request):
        """Get yield history for different periods"""
        from app.services.analytics import AnalyticsService

        try:
            period = request.query_params.get('period', '30d')
            period_days = {
                '7d': 7,
                '30d': 30,
                '90d': 90,
                '1y': 365
            }.get(period, 30)

            analytics_service = AnalyticsService()
            yield_history = analytics_service.get_yield_history(request.user.id, period_days)

            return Response({
                'yield_history': yield_history,
                'period': period
            })

        except Exception as e:
            logger.error(f"Failed to fetch yield history: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ProtocolMetricsViewSet(APIView):
    """Individual protocol metrics"""
    permission_classes = [permissions.AllowAny]

    def get(self, request, protocol_id):
        """Get metrics for a specific protocol"""
        from app.services.analytics import AnalyticsService

        try:
            analytics_service = AnalyticsService()

            apy = analytics_service.get_protocol_apy(protocol_id)
            tvl = analytics_service.get_protocol_tvl(protocol_id)
            risk_score = analytics_service.get_protocol_risk_score(protocol_id)

            if not apy or not tvl:
                return Response({'error': 'Protocol data not available'}, status=status.HTTP_404_NOT_FOUND)

            return Response({
                'protocol_id': protocol_id,
                'apy': apy,
                'tvl': tvl,
                'risk_score': risk_score,
                'risk_level': analytics_service._get_risk_level(risk_score),
                'last_updated': timezone.now().isoformat()
            })

        except Exception as e:
            logger.error(f"Failed to fetch protocol metrics for {protocol_id}: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RiskAnalyticsViewSet(APIView):
    """Risk analysis and scoring"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get user's risk analytics"""
        from app.services.analytics import AnalyticsService

        try:
            analytics_service = AnalyticsService()

            # Get portfolio analytics (includes risk score)
            portfolio_data = analytics_service.calculate_portfolio_analytics(request.user.id)

            # Get risk breakdown by strategy
            risk_breakdown = {
                'staking': {'risk_score': 20, 'allocation': portfolio_data['allocation'].get('staking', 0)},
                'lending': {'risk_score': 35, 'allocation': portfolio_data['allocation'].get('lending', 0)},
                'liquidity': {'risk_score': 60, 'allocation': portfolio_data['allocation'].get('liquidity', 0)},
                'other': {'risk_score': 50, 'allocation': portfolio_data['allocation'].get('other', 0)}
            }

            return Response({
                'portfolio_risk_score': portfolio_data['risk_score'],
                'risk_breakdown': risk_breakdown,
                'risk_level': analytics_service._get_risk_level(portfolio_data['risk_score']),
                'recommendations': self._get_risk_recommendations(portfolio_data['risk_score'])
            })

        except Exception as e:
            logger.error(f"Failed to fetch risk analytics: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _get_risk_recommendations(self, risk_score):
        """Generate risk-based recommendations"""
        if risk_score < 25:
            return [
                "Your portfolio is very conservative. Consider adding some higher-yield strategies.",
                "Current risk level is optimal for capital preservation."
            ]
        elif risk_score < 50:
            return [
                "Balanced risk profile. Monitor market conditions regularly.",
                "Consider diversifying across more protocols."
            ]
        elif risk_score < 75:
            return [
                "Moderate to high risk. Consider reducing exposure to volatile strategies.",
                "Regular rebalancing recommended."
            ]
        else:
            return [
                "High risk profile. Consider reducing overall risk exposure.",
                "Implement stop-loss mechanisms and diversify across safer protocols."
            ]


class MPesaCallbackView(APIView):
    """Handle M-Pesa webhook callbacks"""
    permission_classes = [permissions.AllowAny]  # M-Pesa doesn't send auth headers
    
    def post(self, request):
        """Process M-Pesa callback"""
        try:
            callback_data = request.data
            
            # Log callback for debugging
            logger.info(f"M-Pesa callback received: {json.dumps(callback_data)}")
            
            # Determine callback type
            if 'Body' in callback_data and 'stkCallback' in callback_data['Body']:
                # STK Push callback
                result = MPesaCallbackHandler.handle_stk_callback(callback_data)
            elif 'Result' in callback_data:
                # B2C callback
                result = MPesaCallbackHandler.handle_b2c_callback(callback_data)
            else:
                logger.warning(f"Unknown callback format: {callback_data}")
                return Response({'error': 'Unknown callback format'}, status=status.HTTP_400_BAD_REQUEST)
            
            if result.get('success'):
                return Response({'success': True}, status=status.HTTP_200_OK)
            else:
                logger.error(f"Callback processing failed: {result.get('error')}")
                return Response({'error': result.get('error')}, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"Error processing M-Pesa callback: {str(e)}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TransactionStatusCheckView(APIView):
    """Check transaction status manually"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Check status of a transaction"""
        try:
            transaction_id = request.data.get('transaction_id')
            if not transaction_id:
                return Response({'error': 'Transaction ID required'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Get transaction
            try:
                transaction = Transaction.objects.get(
                    transaction_id=transaction_id,
                    user=request.user
                )
            except Transaction.DoesNotExist:
                return Response({'error': 'Transaction not found'}, status=status.HTTP_404_NOT_FOUND)
            
            # Check if it's an M-Pesa transaction
            if transaction.payment_method != 'mpesa':
                return Response({'error': 'Not an M-Pesa transaction'}, status=status.HTTP_400_BAD_REQUEST)
            
            # If already completed/failed, return current status
            if transaction.status in ['completed', 'failed']:
                return Response({
                    'status': transaction.status,
                    'message': f'Transaction is already {transaction.status}'
                })
            
            # Must have checkout ID for pending transactions
            if not transaction.mpesa_checkout_id:
                return Response({'error': 'No checkout ID available'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Query M-Pesa for status
            mpesa_service = MPesaService()
            result = mpesa_service.query_payment_status(transaction.mpesa_checkout_id)
            
            if result.get('success'):
                # Update transaction status
                transaction.status = 'completed'
                transaction.save()
                
                # Update portfolio
                portfolio = request.user.portfolio
                portfolio.current_balance += transaction.amount
                portfolio.total_deposited += transaction.amount
                portfolio.save()
                
                return Response({
                    'status': 'completed',
                    'message': 'Transaction confirmed'
                })
            else:
                transaction.status = 'failed'
                transaction.error_message = result.get('result_desc', 'Payment failed')
                transaction.save()
                
                return Response({
                    'status': 'failed',
                    'message': result.get('result_desc', 'Payment failed')
                }, status=status.HTTP_200_OK)
                
        except Exception as e:
            logger.error(f"Error checking transaction status: {str(e)}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

