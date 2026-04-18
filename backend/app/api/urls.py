from django.http import JsonResponse
from django.urls import path
from app.api.views import (
    AuthenticationViewSet, LoginView, UserProfileViewSet, PortfolioViewSet,
    DepositViewSet, WithdrawViewSet, BridgeViewSet, TransactionHistoryViewSet,
    PerformanceAnalyticsViewSet, StrategyViewSet, StrategyRecommendationView,
    AlertsViewSet, MPesaCallbackView, TransactionStatusCheckView,
    SettlementReportView, ReconciliationView, HealthView,
    AYCStakingViewSet, GovernanceViewSet, GovernanceVoteView, TokenomicsStatsView,
    AnalyticsViewSet, UserAnalyticsViewSet, ProtocolMetricsViewSet, RiskAnalyticsViewSet,
    WalletViewSet, WalletLoginView, TokenTransferViewSet, SwapViewSet, GasEstimatorViewSet, ContractInteractionViewSet,
    NFTViewSet, DeFiProtocolViewSet
)
from app.api.ai_views import (
    AIMarketAnalysisView, AIOptimizationRecommendationView,
    AIPortfolioRiskAssessmentView, AIAutoRebalanceView, AIEngineStatusView,
    AIDepositView, AIWithdrawView, AIYieldCollectionView,
    AIGasEstimateView, AIContractStateView
)

def api_root(request):
    return JsonResponse({
        'message': 'AfriYield API root',
        'endpoints': [
            'auth/register/', 'profile/', 'portfolio/', 'deposit/', 'withdraw/',
            'transactions/', 'transaction-status/', 'bridge/', 'analytics/',
            'strategies/', 'alerts/', 'mpesa/callback/', 'health/'
        ]
    })

urlpatterns = [
    path('', api_root, name='api_root'),
    path('health/', HealthView.as_view(), name='health'),
    # Authentication
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/register/', AuthenticationViewSet.as_view(), name='register'),
    path('auth/wallet-login/', WalletLoginView.as_view(), name='wallet_login'),
    
    # User Profile
    path('profile/', UserProfileViewSet.as_view(), name='user_profile'),
    
    # Portfolio
    path('portfolio/', PortfolioViewSet.as_view(), name='portfolio'),
    
    # Transactions
    path('deposit/', DepositViewSet.as_view(), name='deposit'),
    path('withdraw/', WithdrawViewSet.as_view(), name='withdraw'),
    path('transactions/', TransactionHistoryViewSet.as_view(), name='transactions'),
    path('transaction-status/', TransactionStatusCheckView.as_view(), name='transaction_status'),
    path('bridge/', BridgeViewSet.as_view(), name='bridge'),
    
    # Analytics
    path('analytics/', PerformanceAnalyticsViewSet.as_view(), name='analytics'),
    
    # AI Engine - Real-time optimization
    path('ai/market-analysis/', AIMarketAnalysisView.as_view(), name='ai_market_analysis'),
    path('ai/recommendation/', AIOptimizationRecommendationView.as_view(), name='ai_recommendation'),
    path('ai/risk-assessment/', AIPortfolioRiskAssessmentView.as_view(), name='ai_risk_assessment'),
    path('ai/auto-rebalance/', AIAutoRebalanceView.as_view(), name='ai_auto_rebalance'),
    path('ai/status/', AIEngineStatusView.as_view(), name='ai_status'),
    
    # AI Contract Operations
    path('ai/deposit/', AIDepositView.as_view(), name='ai_deposit'),
    path('ai/withdraw/', AIWithdrawView.as_view(), name='ai_withdraw'),
    path('ai/collect-yield/', AIYieldCollectionView.as_view(), name='ai_collect_yield'),
    path('ai/gas-estimate/', AIGasEstimateView.as_view(), name='ai_gas_estimate'),
    path('ai/contract-state/', AIContractStateView.as_view(), name='ai_contract_state'),
    
    # Strategies
    path('strategies/', StrategyViewSet.as_view(), name='strategies'),
    path('strategies/recommendation/', StrategyRecommendationView.as_view(), name='strategy_recommendation'),
    
    # Wallet Operations
    path('wallet/', WalletViewSet.as_view(), name='wallet'),
    path('wallet/transfer/', TokenTransferViewSet.as_view(), name='token_transfer'),
    path('wallet/swap/', SwapViewSet.as_view(), name='swap'),
    path('wallet/gas-estimate/', GasEstimatorViewSet.as_view(), name='gas_estimate'),
    path('wallet/contract/', ContractInteractionViewSet.as_view(), name='contract_interaction'),
    path('wallet/nfts/', NFTViewSet.as_view(), name='nfts'),
    
    # DeFi Protocols
    path('defi/protocols/', DeFiProtocolViewSet.as_view(), name='defi_protocols'),
    path('defi/interact/', DeFiProtocolViewSet.as_view(), name='defi_interact'),
    
    # Authentication
    
    # M-Pesa Callbacks
    path('mpesa/callback/', MPesaCallbackView.as_view(), name='mpesa_callback'),
    
    # Settlement & Reconciliation (Admin only)
    path('settlement-report/', SettlementReportView.as_view(), name='settlement_report'),
    path('reconciliation/', ReconciliationView.as_view(), name='reconciliation'),
    
    # Phase 9: Tokenomics
    path('staking/', AYCStakingViewSet.as_view(), name='staking'),
    path('governance/', GovernanceViewSet.as_view(), name='governance'),
    path('governance/<str:proposal_id>/vote/', GovernanceVoteView.as_view(), name='governance_vote'),
    path('tokenomics/stats/', TokenomicsStatsView.as_view(), name='tokenomics_stats'),

    # Phase 10: Analytics Dashboard
    path('analytics/protocols/', AnalyticsViewSet.as_view(), name='protocols_analytics'),
    path('analytics/user/', UserAnalyticsViewSet.as_view(), name='user_analytics'),
    path('analytics/user/history/', UserAnalyticsViewSet.as_view(), name='user_analytics_history'),
    path('analytics/protocol/<str:protocol_id>/', ProtocolMetricsViewSet.as_view(), name='protocol_metrics'),
    path('analytics/risk/', RiskAnalyticsViewSet.as_view(), name='risk_analytics'),
]

