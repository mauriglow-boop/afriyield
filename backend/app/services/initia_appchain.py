import os
import json
import requests
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class InitiaAppchainService:
    """
    Service for interacting with the Initia appchain
    Handles blockchain queries, transactions, and state management
    """

    def __init__(self):
        self.rpc_url = getattr(settings, 'APPCHAIN_RPC_URL', 'http://localhost:26657')
        self.rest_url = getattr(settings, 'APPCHAIN_REST_URL', 'http://localhost:1317')
        self.evm_rpc_url = getattr(settings, 'APPCHAIN_EVM_RPC_URL', 'http://localhost:8545')
        self.chain_id = getattr(settings, 'APPCHAIN_CHAIN_ID', 'afriyield-1')
        self.timeout = 30

        # Test connection on initialization
        self._test_connection()

    def _test_connection(self) -> bool:
        """Test connection to the appchain"""
        try:
            response = requests.get(f"{self.rpc_url}/status", timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                network = data.get('result', {}).get('node_info', {}).get('network')
                if network == self.chain_id:
                    logger.info(f"Successfully connected to Initia appchain: {network}")
                    return True
            logger.error(f"Failed to connect to appchain: {response.status_code}")
            return False
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False

    def get_block_height(self) -> Optional[int]:
        """Get current block height"""
        try:
            response = requests.get(f"{self.rpc_url}/status", timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                return int(data.get('result', {}).get('sync_info', {}).get('latest_block_height', 0))
            return None
        except Exception as e:
            logger.error(f"Failed to get block height: {str(e)}")
            return None

    def get_balance(self, address: str, denom: str = 'uinit') -> Optional[Decimal]:
        """Get account balance for specific denomination"""
        try:
            url = f"{self.rest_url}/cosmos/bank/v1beta1/balances/{address}"
            response = requests.get(url, timeout=self.timeout)

            if response.status_code == 200:
                data = response.json()
                balances = data.get('balances', [])

                for balance in balances:
                    if balance.get('denom') == denom:
                        amount = balance.get('amount', '0')
                        return Decimal(amount)

            return Decimal('0')
        except Exception as e:
            logger.error(f"Failed to get balance for {address}: {str(e)}")
            return None

    def get_account_info(self, address: str) -> Optional[Dict]:
        """Get account information"""
        try:
            url = f"{self.rest_url}/cosmos/auth/v1beta1/accounts/{address}"
            response = requests.get(url, timeout=self.timeout)

            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Failed to get account info for {address}: {str(e)}")
            return None

    def get_transaction(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction details by hash"""
        try:
            url = f"{self.rpc_url}/tx?hash=0x{tx_hash}"
            response = requests.get(url, timeout=self.timeout)

            if response.status_code == 200:
                data = response.json()
                if data.get('result'):
                    return data['result']
            return None
        except Exception as e:
            logger.error(f"Failed to get transaction {tx_hash}: {str(e)}")
            return None

    def get_block_transactions(self, height: int) -> List[Dict]:
        """Get transactions in a specific block"""
        try:
            url = f"{self.rpc_url}/block_results?height={height}"
            response = requests.get(url, timeout=self.timeout)

            if response.status_code == 200:
                data = response.json()
                txs = data.get('result', {}).get('txs_results', [])
                return txs
            return []
        except Exception as e:
            logger.error(f"Failed to get block transactions for height {height}: {str(e)}")
            return []

    def estimate_gas(self, tx_data: Dict) -> Optional[int]:
        """Estimate gas for a transaction"""
        try:
            # For Initia, we can use a simple estimation
            # In production, you'd want more sophisticated gas estimation
            base_gas = 21000  # Base gas for simple transfers

            # Add gas for data
            data_size = len(json.dumps(tx_data).encode('utf-8'))
            data_gas = data_size * 68  # ~68 gas per byte

            return base_gas + data_gas
        except Exception as e:
            logger.error(f"Failed to estimate gas: {str(e)}")
            return None

    def get_network_stats(self) -> Dict:
        """Get network statistics"""
        try:
            status_response = requests.get(f"{self.rpc_url}/status", timeout=self.timeout)
            validators_response = requests.get(f"{self.rpc_url}/validators", timeout=self.timeout)

            stats = {
                'chain_id': self.chain_id,
                'block_height': 0,
                'validator_count': 0,
                'network_status': 'offline'
            }

            if status_response.status_code == 200:
                status_data = status_response.json()
                sync_info = status_data.get('result', {}).get('sync_info', {})
                stats['block_height'] = int(sync_info.get('latest_block_height', 0))
                stats['network_status'] = 'online'

            if validators_response.status_code == 200:
                validators_data = validators_response.json()
                validators = validators_data.get('result', {}).get('validators', [])
                stats['validator_count'] = len(validators)

            return stats
        except Exception as e:
            logger.error(f"Failed to get network stats: {str(e)}")
            return {
                'chain_id': self.chain_id,
                'block_height': 0,
                'validator_count': 0,
                'network_status': 'error'
            }

    def get_token_info(self, contract_address: Optional[str] = None) -> Dict:
        """Get token information"""
        if contract_address:
            # For ERC-20 tokens on EVM
            return self._get_evm_token_info(contract_address)
        else:
            # For native token
            return {
                'symbol': 'INIT',
                'name': 'Initia',
                'decimals': 6,
                'contract_address': None,
                'total_supply': '1000000000000000',  # 1B with 6 decimals
                'is_native': True
            }

    def _get_evm_token_info(self, contract_address: str) -> Dict:
        """Get EVM token information via EVM RPC"""
        try:
            # This would require web3.py with EVM RPC connection
            # For now, return basic structure
            return {
                'symbol': 'UNKNOWN',
                'name': 'Unknown Token',
                'decimals': 18,
                'contract_address': contract_address,
                'total_supply': '0',
                'is_native': False
            }
        except Exception as e:
            logger.error(f"Failed to get EVM token info: {str(e)}")
            return {}

    def validate_address(self, address: str) -> bool:
        """Validate Initia address format"""
        # Initia addresses start with 'init1' and are 39-59 characters
        return address.startswith('init1') and 39 <= len(address) <= 59

    def format_amount(self, amount: str, decimals: int = 6) -> str:
        """Format amount with proper decimals"""
        try:
            if not amount or amount == '0':
                return '0.000000'

            # Convert from smallest unit to readable format
            value = Decimal(amount) / Decimal(10 ** decimals)
            return f"{value:.6f}"
        except Exception:
            return amount

    def parse_amount(self, amount: str, decimals: int = 6) -> str:
        """Parse amount to smallest unit"""
        try:
            value = Decimal(amount)
            smallest_unit = value * Decimal(10 ** decimals)
            return str(int(smallest_unit))
        except Exception:
            return amount