from django.core.management.base import BaseCommand
from django.utils import timezone
from app.models import ProtocolMetrics, UserAnalytics, AnalyticsSnapshot
from decimal import Decimal

class Command(BaseCommand):
    help = 'Populate initial analytics data for development and testing'

    def handle(self, *args, **options):
        self.stdout.write('Populating analytics data...')

        # Create protocol metrics
        protocols_data = [
            {
                'protocol_id': 'lido',
                'protocol_name': 'Lido',
                'apy': Decimal('3.5'),
                'tvl': Decimal('15300000000'),  # $15.3B
                'risk_score': Decimal('15'),
                'risk_level': 'Low'
            },
            {
                'protocol_id': 'aave',
                'protocol_name': 'Aave',
                'apy': Decimal('4.2'),
                'tvl': Decimal('10200000000'),  # $10.2B
                'risk_score': Decimal('25'),
                'risk_level': 'Low'
            },
            {
                'protocol_id': 'uniswap',
                'protocol_name': 'Uniswap',
                'apy': Decimal('6.8'),
                'tvl': Decimal('8500000000'),   # $8.5B
                'risk_score': Decimal('50'),
                'risk_level': 'Medium'
            },
            {
                'protocol_id': 'compound',
                'protocol_name': 'Compound',
                'apy': Decimal('3.2'),
                'tvl': Decimal('7200000000'),   # $7.2B
                'risk_score': Decimal('30'),
                'risk_level': 'Low'
            },
            {
                'protocol_id': 'curve',
                'protocol_name': 'Curve',
                'apy': Decimal('3.8'),
                'tvl': Decimal('5100000000'),   # $5.1B
                'risk_score': Decimal('35'),
                'risk_level': 'Medium'
            },
            {
                'protocol_id': 'yearn',
                'protocol_name': 'Yearn',
                'apy': Decimal('5.2'),
                'tvl': Decimal('2300000000'),   # $2.3B
                'risk_score': Decimal('55'),
                'risk_level': 'Medium'
            },
            {
                'protocol_id': 'balancer',
                'protocol_name': 'Balancer',
                'apy': Decimal('4.5'),
                'tvl': Decimal('1800000000'),   # $1.8B
                'risk_score': Decimal('45'),
                'risk_level': 'Medium'
            },
            {
                'protocol_id': 'afri_yield',
                'protocol_name': 'AfriYield',
                'apy': Decimal('5.1'),
                'tvl': Decimal('500000000'),    # $500M
                'risk_score': Decimal('40'),
                'risk_level': 'Medium'
            }
        ]

        for protocol_data in protocols_data:
            ProtocolMetrics.objects.get_or_create(
                protocol_id=protocol_data['protocol_id'],
                defaults=protocol_data
            )

        self.stdout.write(self.style.SUCCESS(f'Created {len(protocols_data)} protocol metrics'))

        # Create sample analytics snapshot
        snapshot_data = {
            'snapshot_type': 'daily',
            'snapshot_date': timezone.now().date(),
            'total_tvl': Decimal('50000000000'),  # $50B
            'total_users': 1250,
            'total_transactions': 15420,
            'protocols_data': {
                'lido': {'apy': 3.5, 'tvl': 15300000000},
                'aave': {'apy': 4.2, 'tvl': 10200000000},
                'afri_yield': {'apy': 5.1, 'tvl': 500000000}
            },
            'average_apy': Decimal('4.3'),
            'total_yield_distributed': Decimal('1250000')
        }

        AnalyticsSnapshot.objects.get_or_create(
            snapshot_type=snapshot_data['snapshot_type'],
            snapshot_date=snapshot_data['snapshot_date'],
            defaults=snapshot_data
        )

        self.stdout.write(self.style.SUCCESS('Created analytics snapshot'))

        self.stdout.write(self.style.SUCCESS('Analytics data populated successfully!'))