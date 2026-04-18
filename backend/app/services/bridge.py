"""
Bridge service for cross-chain operations
"""

import os
import json
import logging
from decimal import Decimal
import requests
from web3 import Web3
from app.models import Transaction, UserProfile
from app.services.realtime import publish_transaction_update

logger = logging.getLogger(__name__)


class BridgeService:
    """Handle bridge operations between Ethereum and Initia Appchain"""

    def __init__(self):
        self.web3 = Web3(Web3.HTTPProvider(os.getenv('ETHEREUM_RPC_URL', 'http://localhost:8545')))
        self.bridge_contract_address = os.getenv('BRIDGE_CONTRACT_ADDRESS')
        self.wrapped_token_address = os.getenv('WRAPPED_TOKEN_ADDRESS')
        self.bridge_api_url = os.getenv('BRIDGE_API_URL')

        # Load ABIs (simplified for production integration)
        self.bridge_abi = json.loads(os.getenv('BRIDGE_ABI', '[]'))
        self.wrapped_abi = json.loads(os.getenv('WRAPPED_ABI', '[]'))

        if self.bridge_contract_address:
            self.bridge_contract = self.web3.eth.contract(
                address=self.bridge_contract_address,
                abi=self.bridge_abi
            )

        if self.wrapped_token_address:
            self.wrapped_contract = self.web3.eth.contract(
                address=self.wrapped_token_address,
                abi=self.wrapped_abi
            )

    def initiate_bridge_in(self, user_address: str, amount: Decimal, asset: str) -> dict:
        """
        Initiate bridge-in from Ethereum to Initia
        """
        try:
            # Find user by ethereum address
            try:
                user_profile = UserProfile.objects.get(ethereum_address=user_address)
                user = user_profile.user
            except UserProfile.DoesNotExist:
                return {'success': False, 'error': 'User not found'}

            transaction = Transaction.objects.create(
                user=user,
                transaction_type='bridge_in',
                amount=amount,
                asset=asset,
                status='pending',
                payment_method='crypto',
                metadata={'direction': 'in', 'source_chain': 'ethereum'}
            )

            if not self.bridge_api_url:
                transaction.status = 'failed'
                transaction.metadata = {
                    **transaction.metadata,
                    'error': 'Bridge API URL not configured'
                }
                transaction.save()
                return {'success': False, 'error': 'Bridge API URL not configured'}

            payload = {
                'user_address': user_address,
                'amount': str(amount),
                'asset': asset,
                'direction': 'in',
                'source_chain': 'ethereum',
                'target_chain': 'initia',
                'transaction_id': str(transaction.transaction_id)
            }

            response = requests.post(
                f"{self.bridge_api_url}/bridge/in",
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            transaction.status = data.get('status', 'processing')
            transaction.tx_hash = data.get('tx_hash', transaction.tx_hash)
            transaction.metadata = {
                **transaction.metadata,
                'bridge_response': data
            }
            transaction.save()
            publish_transaction_update(transaction)

            return {
                'success': True,
                'transaction_id': str(transaction.transaction_id),
                'tx_hash': transaction.tx_hash
            }

        except Exception as e:
            logger.error(f"Bridge-in failed: {str(e)}")
            return {'success': False, 'error': str(e)}

    def initiate_bridge_out(self, user_address: str, amount: Decimal, asset: str) -> dict:
        """
        Initiate bridge-out from Initia to Ethereum
        """
        try:
            # Find user by ethereum address
            try:
                user_profile = UserProfile.objects.get(ethereum_address=user_address)
                user = user_profile.user
            except UserProfile.DoesNotExist:
                return {'success': False, 'error': 'User not found'}

            transaction = Transaction.objects.create(
                user=user,
                transaction_type='bridge_out',
                amount=amount,
                asset=asset,
                status='pending',
                payment_method='crypto',
                metadata={'direction': 'out', 'target_chain': 'ethereum'}
            )

            if not self.bridge_api_url:
                transaction.status = 'failed'
                transaction.metadata = {
                    **transaction.metadata,
                    'error': 'Bridge API URL not configured'
                }
                transaction.save()
                return {'success': False, 'error': 'Bridge API URL not configured'}

            payload = {
                'user_address': user_address,
                'amount': str(amount),
                'asset': asset,
                'direction': 'out',
                'source_chain': 'initia',
                'target_chain': 'ethereum',
                'transaction_id': str(transaction.transaction_id)
            }

            response = requests.post(
                f"{self.bridge_api_url}/bridge/out",
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            transaction.status = data.get('status', 'processing')
            transaction.tx_hash = data.get('tx_hash', transaction.tx_hash)
            transaction.metadata = {
                **transaction.metadata,
                'bridge_response': data
            }
            transaction.save()
            publish_transaction_update(transaction)

            return {
                'success': True,
                'transaction_id': str(transaction.transaction_id),
                'tx_hash': transaction.tx_hash
            }

        except Exception as e:
            logger.error(f"Bridge-out failed: {str(e)}")
            return {'success': False, 'error': str(e)}

    def get_bridge_status(self, transaction_id: str) -> dict:
        """
        Check bridge transaction status
        """
        try:
            transaction = Transaction.objects.get(transaction_id=transaction_id)
            return {
                'status': transaction.status,
                'tx_hash': transaction.tx_hash,
                'amount': str(transaction.amount),
                'asset': transaction.asset
            }
        except Transaction.DoesNotExist:
            return {'error': 'Transaction not found'}