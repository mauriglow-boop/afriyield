import { useEffect, useState } from 'react';
import { apiService } from '../services/api';

interface PortfolioPosition {
  asset: string;
  balance: number;
  value: number;
  protocol: string;
}

interface TransactionRow {
  id: string;
  type: string;
  amount: number;
  asset: string;
  status: string;
  timestamp: string;
}

interface PortfolioData {
  total_value: number;
  total_yield_earned: number;
  current_apy: number;
  risk_level: string;
  strategies: Array<any>;
}

export function Portfolio() {
  const [portfolio, setPortfolio] = useState<PortfolioData | null>(null);
  const [transactions, setTransactions] = useState<TransactionRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      try {
        const [portfolioRes, txRes] = await Promise.all([
          apiService.getPortfolio(),
          apiService.getTransactions(),
        ]);
        const portfolioData = portfolioRes.data || {};
        setPortfolio({
          total_value: Number(portfolioData.total_value ?? 0),
          total_yield_earned: Number(portfolioData.total_yield_earned ?? 0),
          current_apy: Number(portfolioData.current_apy ?? 0),
          risk_level: portfolioData.risk_level || 'balanced',
          strategies: portfolioData.strategies || [],
        });
        setTransactions(txRes.data.results || txRes.data || []);
      } catch (err) {
        setError('Unable to load portfolio data.');
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  const positions = portfolio?.strategies?.map((strategy) => ({
    asset: strategy.strategy?.name || 'Strategy',
    balance: Number(strategy.invested_amount ?? 0),
    value: Number(strategy.earned_yield ?? 0),
    protocol: strategy.strategy?.strategy_type || 'n/a',
  })) || [];

  return (
    <section className="space-y-6">
      <div className="section-card p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Portfolio</p>
            <h1 className="mt-3 text-3xl font-semibold text-white">Capital and yield dashboard</h1>
          </div>
          <button className="rounded-3xl bg-emerald px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-emerald/90">
            Manage funds
          </button>
        </div>
      </div>

      {loading ? (
        <div className="section-card p-10 text-center text-slate-200">Loading portfolio...</div>
      ) : error ? (
        <div className="section-card p-10 text-center text-rose-300">{error}</div>
      ) : (
        <div className="grid gap-6 xl:grid-cols-[1.25fr_0.85fr]">
          <div className="space-y-6">
            <div className="section-card p-6">
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-3xl bg-slate-950/80 p-5">
                  <p className="text-sm text-slate-400">Portfolio Value</p>
                  <p className="mt-3 text-3xl font-semibold text-white">${portfolio?.total_value.toLocaleString()}</p>
                </div>
                <div className="rounded-3xl bg-slate-950/80 p-5">
                  <p className="text-sm text-slate-400">Total Yield</p>
                  <p className="mt-3 text-3xl font-semibold text-white">${portfolio?.total_yield_earned.toLocaleString()}</p>
                </div>
                <div className="rounded-3xl bg-slate-950/80 p-5">
                  <p className="text-sm text-slate-400">Risk Level</p>
                  <p className="mt-3 text-3xl font-semibold text-white">{portfolio?.risk_level}</p>
                </div>
              </div>
            </div>

            <div className="section-card p-6">
              <h2 className="text-xl font-semibold text-white">Holdings</h2>
              <div className="mt-5 space-y-3">
                {positions.map((position, idx) => (
                  <div key={`${position.asset}-${idx}`} className="rounded-3xl bg-slate-950/80 p-5">
                    <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                      <div>
                        <p className="text-sm text-slate-400">{position.asset}</p>
                        <p className="text-lg font-semibold text-white">{position.balance.toLocaleString()} • ${position.value.toLocaleString()}</p>
                      </div>
                      <p className="text-sm text-slate-300">{position.protocol}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="section-card p-6">
            <h2 className="text-xl font-semibold text-white">Recent transactions</h2>
            <div className="mt-5 space-y-3">
              {transactions.map((tx) => (
                <div key={tx.id} className="rounded-3xl bg-slate-950/80 p-5">
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <p className="text-sm text-slate-400">{tx.type}</p>
                      <p className="text-lg font-semibold text-white">{tx.asset} • ${tx.amount.toLocaleString()}</p>
                    </div>
                    <div className="text-sm text-slate-300">{tx.status}</div>
                  </div>
                  <p className="mt-3 text-xs uppercase tracking-[0.24em] text-slate-500">{tx.timestamp}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
