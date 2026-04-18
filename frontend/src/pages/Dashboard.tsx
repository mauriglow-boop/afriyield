import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { StatCard } from '../components/StatCard';
import { LoadingCard, ErrorCard } from '../components/Loading';
import { LineChart, PieChart } from '../components/Charts';
import { WalletConnect } from '../components/WalletConnect';
import { useWallet } from '../contexts/WalletContext';
import { useNotificationHelpers } from '../components/Notifications';
import { TrendingUp, TrendingDown, DollarSign, Target, Shield, Zap, Wallet } from 'lucide-react';

interface PortfolioData {
  total_balance: number;
  total_yield: number;
  apy: number;
  risk_level: string;
  allocation: Record<string, number>;
}

interface AnalyticsData {
  summary: {
    current_value: number;
    gain: number;
    gain_percent: number;
  };
  performance: Array<{ date: string; value: number; yield: number }>;
}

export function Dashboard() {
  const [portfolio, setPortfolio] = useState<PortfolioData | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [apiConnected, setApiConnected] = useState(false);
  const { isConnected: walletConnected } = useWallet();
  const { success, error: notifyError } = useNotificationHelpers();
  const navigate = useNavigate();
  const hasLoadedOnce = useRef(false);

  const isAuthenticated = typeof window !== 'undefined' && Boolean(localStorage.getItem('afriToken'));

  useEffect(() => {
    if (isAuthenticated && !walletConnected) {
      navigate('/app/wallet');
    }
  }, [isAuthenticated, walletConnected, navigate]);

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      try {
        // Test API connection first
        await apiService.health();
        setApiConnected(true);

        // Try to load authenticated data
        try {
          const [portfolioRes, analyticsRes] = await Promise.all([
            apiService.getPortfolio(),
            apiService.getAnalytics('30d'),
          ]);

          const portfolioData = portfolioRes.data || {};
          setPortfolio({
            total_balance: Number(portfolioData.total_value ?? 0),
            total_yield: Number(portfolioData.total_yield_earned ?? 0),
            apy: Number(portfolioData.current_apy ?? 0),
            risk_level: portfolioData.risk_level || 'balanced',
            allocation: {
              staking: Number(portfolioData.allocation_staking ?? 0),
              lending: Number(portfolioData.allocation_lending ?? 0),
              lp: Number(portfolioData.allocation_lp ?? 0),
            },
          });

          const analyticsData = analyticsRes.data || {};
          setAnalytics({
            summary: {
              current_value: Number(analyticsData.total_value ?? 0),
              gain: Number(analyticsData.total_yield ?? 0),
              gain_percent: Number(analyticsData.roi_percent ?? 0),
            },
            performance: (analyticsData.last_30_days || []).map((snapshot: any) => ({
              date: snapshot.snapshot_date,
              value: Number(snapshot.portfolio_value ?? 0),
              yield: Number(snapshot.yield_earned ?? 0),
            })),
          });

          if (!hasLoadedOnce.current) {
            success('Dashboard data loaded successfully');
            hasLoadedOnce.current = true;
          }
        } catch (authErr: any) {
          // User is not authenticated - show message
          if (authErr.response?.status === 401 || authErr.message?.includes('not provided')) {
            setError('Please connect your wallet or login to view your portfolio');
          } else {
            throw authErr;
          }
        }
      } catch (err: any) {
        const errorMessage = err.response?.data?.detail || 'Unable to load dashboard data. Please try again.';
        setError(errorMessage);
        notifyError('Connection Issue', errorMessage);
        setApiConnected(false);
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, [success, notifyError]);

  const stats = portfolio
    ? [
        {
          title: 'Total Portfolio',
          value: `$${portfolio.total_balance.toLocaleString()}`,
          caption: '+ Live',
          accent: 'gold' as const,
          icon: DollarSign
        },
        {
          title: 'Current APY',
          value: `${portfolio.apy.toFixed(2)}%`,
          caption: 'Projected',
          accent: 'emerald' as const,
          icon: TrendingUp
        },
        {
          title: 'Risk Score',
          value: portfolio.risk_level,
          caption: 'Adaptive',
          accent: 'sunset' as const,
          icon: Shield
        },
      ]
    : [];

  const chartData = analytics?.performance.map(p => ({
    label: new Date(p.date).toLocaleDateString(),
    value: p.value
  })) || [];
  const allocationData = portfolio?.allocation ? Object.entries(portfolio.allocation).map(([key, value]) => ({
    label: key,
    value: value,
    color: key === 'staking' ? '#627EEA' : key === 'lending' ? '#F7931A' : '#2775CA'
  })) : [];

  if (loading) {
    return (
      <section className="space-y-6">
        <LoadingCard />
        <div className="grid gap-6 xl:grid-cols-[1.4fr_0.9fr]">
          <div className="space-y-6">
            <div className="grid gap-6 md:grid-cols-3">
              {[...Array(3)].map((_, i) => (
                <LoadingCard key={i} className="h-32" />
              ))}
            </div>
            <LoadingCard className="h-64" />
          </div>
          <LoadingCard className="h-96" />
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="space-y-6">
        <div className="section-card p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Dashboard</p>
              <h1 className="mt-3 text-3xl font-semibold text-white">African Web3 yield intelligence</h1>
            </div>
          </div>
        </div>
        
        <ErrorCard
          title="Authentication Required"
          message={error}
          onRetry={() => window.location.reload()}
        />
        <div className="flex flex-wrap gap-3 px-6">
          <button
            onClick={() => navigate('/login')}
            className="rounded-3xl bg-gold px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-gold/90"
          >
            Go to Login
          </button>
          <button
            onClick={() => navigate('/app/defi')}
            className="rounded-3xl border border-white/10 bg-white/5 px-6 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
          >
            Explore DeFi
          </button>
        </div>
        
        {/* Show Demo Section */}
        <div className="section-card p-6">
          <h2 className="mb-4 text-xl font-semibold text-white flex items-center gap-2">
            <Zap className="w-5 h-5 text-gold" />
            Explore Available Protocols
          </h2>
          <p className="mb-6 text-slate-300">
            Browse our integrated DeFi protocols before connecting your wallet:
          </p>
          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-lg border border-white/10 bg-slate-900/50 p-4">
              <h3 className="font-semibold text-white">Uniswap V3</h3>
              <p className="text-sm text-slate-400 mt-1">Decentralized exchange</p>
              <p className="text-sm text-emerald-400 mt-2">APY: 12.5%</p>
            </div>
            <div className="rounded-lg border border-white/10 bg-slate-900/50 p-4">
              <h3 className="font-semibold text-white">Aave</h3>
              <p className="text-sm text-slate-400 mt-1">Lending protocol</p>
              <p className="text-sm text-emerald-400 mt-2">APY: 8.2%</p>
            </div>
            <div className="rounded-lg border border-white/10 bg-slate-900/50 p-4">
              <h3 className="font-semibold text-white">Compound</h3>
              <p className="text-sm text-slate-400 mt-1">Lending protocol</p>
              <p className="text-sm text-emerald-400 mt-2">APY: 6.8%</p>
            </div>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="space-y-6">
      <div className="section-card p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Dashboard</p>
            <h1 className="mt-3 text-3xl font-semibold text-white">African Web3 yield intelligence</h1>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">
              Track portfolio value, yield performance, and strategy health through a premium Web3 interface inspired by African culture and modern DeFi.
            </p>
          </div>
          <div className="rounded-3xl bg-slate-900/70 px-4 py-3 text-sm text-slate-200 flex items-center gap-2">
            <div className={`w-2 h-2 rounded-full animate-pulse ${apiConnected ? 'bg-green-400' : 'bg-red-400'}`}></div>
            {apiConnected ? 'Connected to AfriYield API' : 'API Connection Failed'}
          </div>
        </div>
      </div>

      {isAuthenticated && !walletConnected && (
        <div className="section-card border-2 border-yellow-500/50 bg-gradient-to-r from-yellow-500/10 to-orange-500/10 p-8">
          <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-4">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-yellow-500/20">
                  <Wallet className="h-6 w-6 text-yellow-400" />
                </div>
                <div>
                  <p className="text-sm uppercase tracking-[0.24em] text-yellow-300 font-semibold">Action Required</p>
                  <h2 className="text-2xl font-bold text-white">Connect Your Wallet to Continue</h2>
                </div>
              </div>
              <p className="text-slate-300 text-lg leading-relaxed mb-4">
                You are logged in, but connecting your wallet is required to access DeFi features, manage your portfolio, and start earning yields. This is a mandatory step for security and functionality.
              </p>
              <div className="flex flex-wrap gap-4 text-sm">
                <div className="flex items-center gap-2 text-slate-400">
                  <Shield className="h-4 w-4" />
                  <span>Secure wallet connection</span>
                </div>
                <div className="flex items-center gap-2 text-slate-400">
                  <Zap className="h-4 w-4" />
                  <span>Access all DeFi features</span>
                </div>
                <div className="flex items-center gap-2 text-slate-400">
                  <TrendingUp className="h-4 w-4" />
                  <span>Start earning yields</span>
                </div>
              </div>
            </div>
            <div className="flex flex-col gap-4 sm:min-w-[200px]">
              <WalletConnect />
              <p className="text-xs text-slate-500 text-center">
                Supports MetaMask, Binance Chain Wallet & more
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-[1.4fr_0.9fr]">
        <div className="space-y-6">
          <div className="grid gap-6 md:grid-cols-3">
            {stats.map((stat) => (
              <StatCard key={stat.title} {...stat} />
            ))}
          </div>

          <div className="section-card p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-xl font-semibold text-white">Portfolio Performance</h2>
              <div className="flex items-center gap-2 text-sm">
                <TrendingUp className="w-4 h-4 text-green-400" />
                <span className="text-green-400">+{analytics?.summary.gain_percent.toFixed(2)}%</span>
              </div>
            </div>
            <div className="h-64">
              <LineChart data={chartData} height={250} />
            </div>
          </div>

          <div className="section-card p-6">
            <h2 className="text-xl font-semibold text-white">Portfolio summary</h2>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div className="rounded-3xl bg-gradient-to-br from-slate-950/75 to-slate-900/75 p-5 border border-slate-800/50">
                <div className="flex items-center gap-2 mb-2">
                  <Zap className="w-5 h-5 text-yellow-400" />
                  <p className="text-sm text-slate-400">Total yield this month</p>
                </div>
                <p className="text-3xl font-semibold text-white">${portfolio?.total_yield.toLocaleString()}</p>
                <p className="text-sm text-green-400 mt-1">+12.5% from last month</p>
              </div>
              <div className="rounded-3xl bg-gradient-to-br from-slate-950/75 to-slate-900/75 p-5 border border-slate-800/50">
                <div className="flex items-center gap-2 mb-2">
                  <Target className="w-5 h-5 text-blue-400" />
                  <p className="text-sm text-slate-400">Current portfolio value</p>
                </div>
                <p className="text-3xl font-semibold text-white">${analytics?.summary.current_value.toLocaleString()}</p>
                <p className="text-sm text-green-400 mt-1">+{analytics?.summary.gain_percent.toFixed(2)}% today</p>
              </div>
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <div className="section-card p-6">
            <h2 className="text-xl font-semibold text-white mb-6">Asset Allocation</h2>
            <div className="flex justify-center mb-6">
              <PieChart data={allocationData} size={200} />
            </div>
            <div className="space-y-3">
              {allocationData.map((item) => (
                <div key={item.label} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div
                      className="w-3 h-3 rounded-full"
                      style={{ backgroundColor: item.color }}
                    />
                    <span className="text-sm text-slate-300">{item.label}</span>
                  </div>
                  <span className="text-sm font-medium text-white">{item.value.toFixed(1)}%</span>
                </div>
              ))}
            </div>
          </div>

          <div className="section-card p-6">
            <h2 className="text-xl font-semibold text-white mb-6">Yield Performance</h2>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 rounded-lg bg-slate-900/50">
                <div>
                  <p className="text-sm text-slate-400">Daily Yield</p>
                  <p className="text-lg font-semibold text-green-400">+$24.50</p>
                </div>
                <TrendingUp className="w-6 h-6 text-green-400" />
              </div>
              <div className="flex items-center justify-between p-4 rounded-lg bg-slate-900/50">
                <div>
                  <p className="text-sm text-slate-400">Weekly Yield</p>
                  <p className="text-lg font-semibold text-green-400">+$156.80</p>
                </div>
                <TrendingUp className="w-6 h-6 text-green-400" />
              </div>
              <div className="flex items-center justify-between p-4 rounded-lg bg-slate-900/50">
                <div>
                  <p className="text-sm text-slate-400">Risk Level</p>
                  <p className="text-lg font-semibold text-yellow-400">{portfolio?.risk_level}</p>
                </div>
                <Shield className="w-6 h-6 text-yellow-400" />
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
