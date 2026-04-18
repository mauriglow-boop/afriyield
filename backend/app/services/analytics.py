import requests
from decimal import Decimal
from django.conf import settings
from django.core.cache import cache
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class AnalyticsService:
    """Service for fetching and processing DeFi analytics data"""

    COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
    DEFILLAMA_BASE_URL = "https://api.llama.fi"

    def __init__(self):
        self.cache_timeout = 300  # 5 minutes

    def _get_protocol_metric(self, protocol_name: str):
        from ..models import ProtocolMetrics

        protocol_name_key = protocol_name.lower()
        return ProtocolMetrics.objects.filter(protocol_id=protocol_name_key).first()

    def get_protocol_apy(self, protocol_name: str) -> Optional[float]:
        """Fetch current APY for a specific protocol"""
        cache_key = f"protocol_apy_{protocol_name}"

        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return cached_data

        try:
            record = self._get_protocol_metric(protocol_name)
            if record and record.apy is not None:
                apy = float(record.apy)
                cache.set(cache_key, apy, self.cache_timeout)
                return apy

            logger.warning(f"No APY record found for protocol {protocol_name}")
            cache.set(cache_key, None, self.cache_timeout)
            return None

        except Exception as e:
            logger.error(f"Failed to fetch APY for {protocol_name}: {e}")
            return None

    def get_protocol_tvl(self, protocol_name: str) -> Optional[float]:
        """Fetch TVL for a specific protocol"""
        cache_key = f"protocol_tvl_{protocol_name}"

        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return cached_data

        try:
            record = self._get_protocol_metric(protocol_name)
            if record and record.tvl is not None:
                tvl = float(record.tvl)
                cache.set(cache_key, tvl, self.cache_timeout)
                return tvl

            logger.warning(f"No TVL record found for protocol {protocol_name}")
            cache.set(cache_key, None, self.cache_timeout)
            return None

        except Exception as e:
            logger.error(f"Failed to fetch TVL for {protocol_name}: {e}")
            return None

    def get_protocol_risk_score(self, protocol_name: str) -> float:
        """Fetch risk score for a protocol from stored metrics"""
        cache_key = f"protocol_risk_{protocol_name}"

        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return cached_data

        try:
            record = self._get_protocol_metric(protocol_name)
            if record and record.risk_score is not None:
                risk_score = float(record.risk_score)
                cache.set(cache_key, risk_score, self.cache_timeout)
                return risk_score

            logger.warning(f"No risk score record found for protocol {protocol_name}")
            cache.set(cache_key, 0.0, self.cache_timeout)
            return 0.0

        except Exception as e:
            logger.error(f"Failed to fetch risk score for {protocol_name}: {e}")
            return 0.0

    def get_protocols_comparison(self) -> List[Dict]:
        """Get comparison data for available protocols from the database"""
        from ..models import ProtocolMetrics

        comparison_data = []
        protocols = ProtocolMetrics.objects.order_by('-apy').all()

        for protocol in protocols:
            comparison_data.append({
                'name': protocol.protocol_name or protocol.protocol_id.replace('_', ' ').title(),
                'protocol_id': protocol.protocol_id,
                'apy': float(protocol.apy or 0.0),
                'tvl': float(protocol.tvl or 0.0),
                'risk_score': float(protocol.risk_score or 0.0),
                'risk_level': protocol.risk_level or self._get_risk_level(float(protocol.risk_score or 0.0))
            })

        return comparison_data

    def _get_risk_level(self, risk_score: float) -> str:
        """Convert risk score to risk level"""
        if risk_score <= 25:
            return 'Low'
        elif risk_score <= 50:
            return 'Medium'
        elif risk_score <= 75:
            return 'High'
        else:
            return 'Very High'

    def get_yield_history(self, user_id: int, days: int = 30) -> List[Dict]:
        """Get user's yield history for the specified period"""
        from ..models import Transaction, Portfolio

        try:
            # Get user's transactions in the period
            start_date = datetime.now() - timedelta(days=days)
            transactions = Transaction.objects.filter(
                user_id=user_id,
                timestamp__gte=start_date
            ).order_by('timestamp')

            # Calculate cumulative yield over time
            yield_history = []
            cumulative_yield = Decimal('0')

            for transaction in transactions:
                if transaction.transaction_type in ['yield', 'reward']:
                    cumulative_yield += transaction.amount

                yield_history.append({
                    'date': transaction.timestamp.date().isoformat(),
                    'yield': float(cumulative_yield),
                    'transaction_type': transaction.transaction_type,
                    'amount': float(transaction.amount)
                })

            return yield_history

        except Exception as e:
            logger.error(f"Failed to get yield history for user {user_id}: {e}")
            return []

    def calculate_portfolio_analytics(self, user_id: int) -> Dict:
        """Calculate comprehensive portfolio analytics"""
        from ..models import Portfolio, Transaction
        from decimal import Decimal

        try:
            # Get user's current portfolio
            portfolio = Portfolio.objects.filter(user_id=user_id).first()
            if not portfolio:
                return self._empty_portfolio_analytics()

            # Get all transactions for yield calculation
            transactions = Transaction.objects.filter(user_id=user_id)

            total_deposited = sum(
                float(t.amount) for t in transactions
                if t.transaction_type in ['deposit', 'stake']
            )

            total_withdrawn = sum(
                float(t.amount) for t in transactions
                if t.transaction_type in ['withdraw', 'unstake']
            )

            yield_earned = sum(
                float(t.amount) for t in transactions
                if t.transaction_type in ['yield', 'reward']
            )

            current_balance = portfolio.total_value

            # Calculate ROI and APY
            if total_deposited > 0:
                roi_percent = ((current_balance - (total_deposited - total_withdrawn)) / total_deposited) * 100
                apy = roi_percent * 12 / 100  # Assuming 1 month period
            else:
                roi_percent = 0
                apy = 0

            staking_alloc = float(portfolio.allocation_staking) / 100
            lending_alloc = float(portfolio.allocation_lending) / 100
            lp_alloc = float(portfolio.allocation_lp) / 100
            other_alloc = 1.0 - (staking_alloc + lending_alloc + lp_alloc)

            allocation = {
                'staking': round(staking_alloc, 4),
                'lending': round(lending_alloc, 4),
                'liquidity': round(lp_alloc, 4),
                'other': round(max(other_alloc, 0.0), 4)
            }

            risk_score = self._calculate_portfolio_risk_score(allocation)

            return {
                'total_deposited': total_deposited,
                'current_balance': float(current_balance),
                'yield_earned': yield_earned,
                'roi_percent': round(roi_percent, 2),
                'apy': round(apy, 2),
                'daily_yield': yield_earned / 30,  # Rough daily average
                'allocation': allocation,
                'risk_score': risk_score,
                'last_updated': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Failed to calculate portfolio analytics for user {user_id}: {e}")
            return self._empty_portfolio_analytics()

    def _empty_portfolio_analytics(self) -> Dict:
        """Return empty analytics for users with no portfolio"""
        return {
            'total_deposited': 0,
            'current_balance': 0,
            'yield_earned': 0,
            'roi_percent': 0,
            'apy': 0,
            'daily_yield': 0,
            'allocation': {},
            'risk_score': 0,
            'last_updated': datetime.now().isoformat()
        }

    def _calculate_portfolio_risk_score(self, allocation: Dict[str, float]) -> float:
        """Calculate risk score based on portfolio allocation"""
        # Risk weights for different strategies
        risk_weights = {
            'staking': 20,    # Low risk
            'lending': 35,    # Medium risk
            'liquidity': 60,  # Higher risk
            'other': 50       # Variable risk
        }

        total_risk = 0
        total_allocation = 0

        for strategy, percentage in allocation.items():
            weight = risk_weights.get(strategy, 50)
            total_risk += (weight * percentage)
            total_allocation += percentage

        return total_risk / 100 if total_allocation > 0 else 50