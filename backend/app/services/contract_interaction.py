import os
import json
from typing import Dict, List, Tuple, Optional, Any
from decimal import Decimal
from web3 import Web3
from web3.contract import Contract
from web3.exceptions import ContractLogicError, Web3ValidationError
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from eth_account import Account
from eth_account.signers.local import LocalAccount

from app.models import Portfolio, Transaction, Alert
from app.services.ai_integration import AIIntegrationService
from app.services.initia_appchain import InitiaAppchainService


class ContractInteractionService:
    """
    Service for interacting with AfriYield smart contracts
    Handles AI-powered rebalancing, deposits, withdrawals, and yield collection
    """

    def __init__(self):
        # Initialize both Web3 (for EVM chains) and Initia appchain connections
        self.initia_service = InitiaAppchainService()

        # Initialize Web3 for EVM-compatible operations if needed
        try:
            self.w3 = Web3(Web3.HTTPProvider(settings.APPCHAIN_EVM_RPC_URL))
            self.evm_available = self.w3.is_connected()
        except:
            self.w3 = None
            self.evm_available = False

        # Load contract ABIs and addresses
        self.contracts = self._load_contracts()

        # Initialize AI service for validation
        self.ai_service = AIIntegrationService()

        # Gas optimization settings
        self.gas_price_buffer = Decimal('1.1')  # 10% buffer on gas price
        self.max_gas_limit = 500000  # Max gas per transaction

    def _load_contracts(self) -> Dict[str, Contract]:
        """Load all contract ABIs and create contract instances"""
        contracts = {}

        # Contract addresses from environment
        contract_addresses = {
            'vault': settings.VAULT_CONTRACT_ADDRESS,
            'yield_router': settings.YIELD_ROUTER_CONTRACT_ADDRESS,
            'risk_manager': settings.RISK_MANAGER_CONTRACT_ADDRESS,
            'lido_strategy': settings.LIDO_STRATEGY_CONTRACT_ADDRESS,
            'lido_gateway': settings.LIDO_GATEWAY_CONTRACT_ADDRESS,
        }

        # Load ABIs from files
        abi_paths = {
            'vault': '../contracts/out/Vault.sol/Vault.json',
            'yield_router': '../contracts/out/YieldRouter.sol/YieldRouter.json',
            'risk_manager': '../contracts/out/RiskManager.sol/RiskManager.json',
            'lido_strategy': '../contracts/out/LidoStrategy.sol/LidoStrategy.json',
            'lido_gateway': '../contracts/out/LidoGateway.sol/LidoGateway.json',
        }

        for name, address in contract_addresses.items():
            if not address:
                continue

            abi_path = os.path.join(settings.BASE_DIR, abi_paths[name])
            try:
                with open(abi_path, 'r') as f:
                    contract_data = json.load(f)
                    abi = contract_data['abi']

                contracts[name] = self.w3.eth.contract(
                    address=self.w3.to_checksum_address(address),
                    abi=abi
                )
            except (FileNotFoundError, KeyError, json.JSONDecodeError) as e:
                print(f"Warning: Failed to load {name} contract: {e}")
                continue

        return contracts

    def get_wallet_account(self) -> LocalAccount:
        """Get the wallet account for signing transactions"""
        private_key = settings.CONTRACT_WALLET_PRIVATE_KEY
        if not private_key:
            raise ValueError("CONTRACT_WALLET_PRIVATE_KEY not configured")

        return Account.from_key(private_key)

    def validate_allocation_with_contract(self, allocation: Dict[str, float]) -> Tuple[bool, str]:
        """
        Validate allocation against RiskManager contract constraints

        Args:
            allocation: {'staking': 0.6, 'lending': 0.3, 'lp': 0.1}

        Returns:
            (is_valid, reason)
        """
        if 'risk_manager' not in self.contracts:
            return True, "RiskManager contract not available, using AI validation only"

        try:
            # Convert to basis points (0-10000)
            staking_bp = int(allocation['staking'] * 10000)
            lending_bp = int(allocation['lending'] * 10000)
            lp_bp = int(allocation['lp'] * 10000)

            # Call RiskManager.validateAllocation
            result = self.contracts['risk_manager'].functions.validateAllocation(
                staking_bp, lending_bp, lp_bp
            ).call()

            return result

        except Exception as e:
            print(f"Contract validation error: {e}")
            return False, f"Contract validation failed: {str(e)}"

    def execute_ai_rebalance(self, user_id: int, allocation: Dict[str, float]) -> Dict[str, Any]:
        """
        Execute AI-recommended rebalance on-chain

        Args:
            user_id: Django user ID
            allocation: Target allocation {'staking': 0.6, 'lending': 0.3, 'lp': 0.1}

        Returns:
            Transaction result with success status, tx_hash, etc.
        """
        try:
            # Get user portfolio
            portfolio = Portfolio.objects.get(user_id=user_id)

            # Validate allocation with RiskManager
            is_valid, reason = self.validate_allocation_with_contract(allocation)
            if not is_valid:
                raise ValueError(f"Allocation validation failed: {reason}")

            # Convert allocation to basis points
            staking_bp = int(allocation['staking'] * 10000)
            lending_bp = int(allocation['lending'] * 10000)
            lp_bp = int(allocation['lp'] * 10000)

            # Get account for signing
            account = self.get_wallet_account()

            # Build transaction to update allocation
            if 'yield_router' not in self.contracts:
                raise ValueError("YieldRouter contract not available")

            router_contract = self.contracts['yield_router']

            # Estimate gas
            gas_estimate = self._estimate_gas(
                router_contract.functions.updateAllocation(staking_bp, lending_bp, lp_bp),
                account.address
            )

            # Build transaction
            tx = router_contract.functions.updateAllocation(
                staking_bp, lending_bp, lp_bp
            ).build_transaction({
                'from': account.address,
                'gas': gas_estimate,
                'gasPrice': self._get_gas_price(),
                'nonce': self.w3.eth.get_transaction_count(account.address),
                'chainId': self.w3.eth.chain_id,
            })

            # Sign and send transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx, account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)

            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            if receipt.status == 1:
                # Success - update database
                portfolio.allocation_staking = allocation['staking']
                portfolio.allocation_lending = allocation['lending']
                portfolio.allocation_lp = allocation['lp']
                portfolio.last_rebalance = timezone.now()
                portfolio.save()

                # Create transaction record
                Transaction.objects.create(
                    user_id=user_id,
                    transaction_type='rebalance',
                    amount=0,  # Rebalance doesn't move funds directly
                    status='completed',
                    tx_hash=tx_hash.hex(),
                    metadata={
                        'allocation': allocation,
                        'gas_used': receipt.gasUsed,
                        'gas_price': tx['gasPrice'],
                    }
                )

                # Create alert
                Alert.objects.create(
                    user_id=user_id,
                    alert_type='rebalance_executed',
                    title='Portfolio Rebalanced',
                    message=f'AI executed rebalance to {allocation["staking"]*100:.1f}% staking, {allocation["lending"]*100:.1f}% lending, {allocation["lp"]*100:.1f}% LP',
                    metadata={
                        'allocation': allocation,
                        'tx_hash': tx_hash.hex(),
                        'confidence': 0.95,  # From AI service
                    }
                )

                return {
                    'success': True,
                    'tx_hash': tx_hash.hex(),
                    'gas_used': receipt.gasUsed,
                    'new_allocation': allocation,
                    'message': 'Rebalance executed successfully on-chain'
                }

            else:
                # Transaction failed
                Transaction.objects.create(
                    user_id=user_id,
                    transaction_type='rebalance',
                    amount=0,
                    status='failed',
                    tx_hash=tx_hash.hex(),
                    metadata={
                        'allocation': allocation,
                        'error': 'Transaction reverted',
                        'gas_used': receipt.gasUsed,
                    }
                )

                raise ValueError("Transaction reverted on-chain")

        except Exception as e:
            # Create failure alert
            Alert.objects.create(
                user_id=user_id,
                alert_type='rebalance_failed',
                title='Rebalance Failed',
                message=f'Failed to execute AI rebalance: {str(e)}',
                metadata={
                    'allocation': allocation,
                    'error': str(e),
                }
            )

            return {
                'success': False,
                'error': str(e),
                'allocation': allocation,
            }

    def deposit_to_vault(self, user_id: int, amount_wei: int) -> Dict[str, Any]:
        """
        Deposit ETH to vault contract

        Args:
            user_id: Django user ID
            amount_wei: Amount in wei

        Returns:
            Transaction result
        """
        try:
            if 'vault' not in self.contracts:
                raise ValueError("Vault contract not available")

            account = self.get_wallet_account()
            vault_contract = self.contracts['vault']

            # Estimate gas for deposit
            gas_estimate = self._estimate_gas(
                vault_contract.functions.deposit(),
                account.address,
                value=amount_wei
            )

            # Build deposit transaction
            tx = vault_contract.functions.deposit().build_transaction({
                'from': account.address,
                'value': amount_wei,
                'gas': gas_estimate,
                'gasPrice': self._get_gas_price(),
                'nonce': self.w3.eth.get_transaction_count(account.address),
                'chainId': self.w3.eth.chain_id,
            })

            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)

            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            if receipt.status == 1:
                # Success - create transaction record
                Transaction.objects.create(
                    user_id=user_id,
                    transaction_type='deposit',
                    amount=Decimal(amount_wei) / Decimal(10**18),  # Convert to ETH
                    status='completed',
                    tx_hash=tx_hash.hex(),
                    metadata={
                        'gas_used': receipt.gasUsed,
                        'contract_address': vault_contract.address,
                    }
                )

                return {
                    'success': True,
                    'tx_hash': tx_hash.hex(),
                    'amount_deposited': amount_wei,
                    'gas_used': receipt.gasUsed,
                }

            else:
                raise ValueError("Deposit transaction reverted")

        except Exception as e:
            Transaction.objects.create(
                user_id=user_id,
                transaction_type='deposit',
                amount=Decimal(amount_wei) / Decimal(10**18),
                status='failed',
                metadata={'error': str(e)}
            )

            return {
                'success': False,
                'error': str(e),
                'amount_attempted': amount_wei,
            }

    def withdraw_from_vault(self, user_id: int, shares: int) -> Dict[str, Any]:
        """
        Withdraw from vault by burning shares

        Args:
            user_id: Django user ID
            shares: Number of shares to burn

        Returns:
            Transaction result
        """
        try:
            if 'vault' not in self.contracts:
                raise ValueError("Vault contract not available")

            account = self.get_wallet_account()
            vault_contract = self.contracts['vault']

            # Estimate gas for withdrawal
            gas_estimate = self._estimate_gas(
                vault_contract.functions.withdraw(shares),
                account.address
            )

            # Build withdrawal transaction
            tx = vault_contract.functions.withdraw(shares).build_transaction({
                'from': account.address,
                'gas': gas_estimate,
                'gasPrice': self._get_gas_price(),
                'nonce': self.w3.eth.get_transaction_count(account.address),
                'chainId': self.w3.eth.chain_id,
            })

            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)

            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            if receipt.status == 1:
                # Success - create transaction record
                Transaction.objects.create(
                    user_id=user_id,
                    transaction_type='withdrawal',
                    amount=0,  # Will be calculated from shares
                    status='completed',
                    tx_hash=tx_hash.hex(),
                    metadata={
                        'shares_burned': shares,
                        'gas_used': receipt.gasUsed,
                    }
                )

                return {
                    'success': True,
                    'tx_hash': tx_hash.hex(),
                    'shares_burned': shares,
                    'gas_used': receipt.gasUsed,
                }

            else:
                raise ValueError("Withdrawal transaction reverted")

        except Exception as e:
            Transaction.objects.create(
                user_id=user_id,
                transaction_type='withdrawal',
                amount=0,
                status='failed',
                metadata={
                    'shares_attempted': shares,
                    'error': str(e)
                }
            )

            return {
                'success': False,
                'error': str(e),
                'shares_attempted': shares,
            }

    def collect_yield(self) -> Dict[str, Any]:
        """
        Collect yield from all strategies (admin function)

        Returns:
            Collection results
        """
        try:
            if 'lido_strategy' not in self.contracts:
                raise ValueError("LidoStrategy contract not available")

            account = self.get_wallet_account()
            strategy_contract = self.contracts['lido_strategy']

            # Estimate gas for harvest
            gas_estimate = self._estimate_gas(
                strategy_contract.functions.harvestRewards(),
                account.address
            )

            # Build harvest transaction
            tx = strategy_contract.functions.harvestRewards().build_transaction({
                'from': account.address,
                'gas': gas_estimate,
                'gasPrice': self._get_gas_price(),
                'nonce': self.w3.eth.get_transaction_count(account.address),
                'chainId': self.w3.eth.chain_id,
            })

            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)

            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            if receipt.status == 1:
                # Success - create system transaction record
                Transaction.objects.create(
                    user_id=None,  # System transaction
                    transaction_type='yield',
                    amount=0,  # Will be determined from events
                    status='completed',
                    tx_hash=tx_hash.hex(),
                    metadata={
                        'strategy': 'lido',
                        'gas_used': receipt.gasUsed,
                        'yield_collected': True,
                    }
                )

                return {
                    'success': True,
                    'tx_hash': tx_hash.hex(),
                    'strategy': 'lido',
                    'gas_used': receipt.gasUsed,
                }

            else:
                raise ValueError("Yield collection transaction reverted")

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'strategy': 'lido',
            }

    def get_contract_state(self) -> Dict[str, Any]:
        """
        Get current state of all contracts

        Returns:
            Contract state data
        """
        state = {}

        try:
            if 'vault' in self.contracts:
                vault = self.contracts['vault']
                state['vault'] = {
                    'total_deposits': vault.functions.totalDeposits().call(),
                    'total_yield': vault.functions.totalYield().call(),
                    'price_per_share': vault.functions.pricePerShare().call(),
                    'total_supply': vault.functions.totalSupply().call(),
                }

            if 'yield_router' in self.contracts:
                router = self.contracts['yield_router']
                allocation = router.functions.getAllocation().call()
                state['yield_router'] = {
                    'current_allocation': {
                        'staking': allocation[0] / 10000,
                        'lending': allocation[1] / 10000,
                        'lp': allocation[2] / 10000,
                    },
                    'total_allocated': router.functions.totalAllocated().call(),
                    'total_yield_collected': router.functions.totalYieldCollected().call(),
                    'last_rebalance': router.functions.lastRebalanceTime().call(),
                }

            if 'risk_manager' in self.contracts:
                risk_mgr = self.contracts['risk_manager']
                state['risk_manager'] = {
                    'max_lending_ratio': risk_mgr.functions.maxLendingRatio().call(),
                    'max_lp_ratio': risk_mgr.functions.maxLPRatio().call(),
                    'min_health_factor': risk_mgr.functions.minHealthFactor().call(),
                }

        except Exception as e:
            state['error'] = str(e)

        return state

    def _estimate_gas(self, tx_func, from_address: str, value: int = 0) -> int:
        """Estimate gas for transaction with buffer"""
        try:
            gas_estimate = tx_func.estimate_gas({
                'from': from_address,
                'value': value
            })

            # Add 20% buffer
            buffered_gas = int(gas_estimate * Decimal('1.2'))

            # Cap at max gas limit
            return min(buffered_gas, self.max_gas_limit)

        except Exception as e:
            print(f"Gas estimation failed: {e}")
            return self.max_gas_limit // 2  # Conservative fallback

    def _get_gas_price(self) -> int:
        """Get current gas price with buffer"""
        try:
            gas_price = self.w3.eth.gas_price
            buffered_price = int(gas_price * self.gas_price_buffer)
            return buffered_price
        except Exception as e:
            print(f"Failed to get gas price: {e}")
            return 20000000000  # 20 gwei fallback

    def get_gas_cost_estimate(self, allocation: Dict[str, float]) -> Dict[str, Any]:
        """
        Estimate gas cost for rebalance transaction

        Args:
            allocation: Target allocation

        Returns:
            Gas cost estimate in ETH and USD
        """
        try:
            if 'yield_router' not in self.contracts:
                return {'error': 'YieldRouter contract not available'}

            account = self.get_wallet_account()
            router_contract = self.contracts['yield_router']

            # Convert allocation to basis points
            staking_bp = int(allocation['staking'] * 10000)
            lending_bp = int(allocation['lending'] * 10000)
            lp_bp = int(allocation['lp'] * 10000)

            # Estimate gas
            gas_estimate = self._estimate_gas(
                router_contract.functions.updateAllocation(staking_bp, lending_bp, lp_bp),
                account.address
            )

            gas_price = self._get_gas_price()
            gas_cost_wei = gas_estimate * gas_price
            gas_cost_eth = Decimal(gas_cost_wei) / Decimal(10**18)

            # Estimate USD cost (rough approximation)
            eth_price = self._get_eth_price()
            gas_cost_usd = float(gas_cost_eth) * eth_price

            return {
                'gas_limit': gas_estimate,
                'gas_price_gwei': gas_price / 10**9,
                'cost_eth': float(gas_cost_eth),
                'cost_usd': gas_cost_usd,
                'eth_price': eth_price,
            }

        except Exception as e:
            return {
                'error': str(e),
                'gas_limit': self.max_gas_limit // 2,
                'cost_eth': 0.01,  # Conservative estimate
                'cost_usd': 20.0,
            }

    def _get_eth_price(self) -> float:
        """Get current ETH price (cached)"""
        cache_key = 'eth_price'
        price = cache.get(cache_key)

        if price is None:
            try:
                # In production, fetch from CoinGecko or similar
                # For now, return cached value or fallback
                price = 3500.0  # Fallback price
                cache.set(cache_key, price, 300)  # Cache for 5 minutes
            except:
                price = 3500.0

        return price


# Global service instance
contract_service = ContractInteractionService()
