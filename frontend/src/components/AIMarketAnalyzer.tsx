import { useState, useEffect } from 'react';
import { apiService } from '../services/api';

interface MarketAnalysis {
  timestamp: string;
  eth_price: number;
  market_volatility: number;
  apy_data: {
    staking: number;
    lending: number;
    lp: number;
  };
  market_condition: string;
  risk_level: number;
}

interface Recommendation {
  allocation: {
    staking: number;
    lending: number;
    lp: number;
  };
  action: string;
  reasoning: string;
  confidence: number;
}

export function AIMarketAnalyzer() {
  const [market, setMarket] = useState<MarketAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchMarketAnalysis();
    const interval = setInterval(fetchMarketAnalysis, 300000); // Every 5 minutes
    return () => clearInterval(interval);
  }, []);

  const fetchMarketAnalysis = async () => {
    try {
      const response = await apiService.getAIMarketAnalysis();
      setMarket(response.data.data ?? response.data);
      setError('');
    } catch (err) {
      setError('Failed to fetch market data');
      console.error('Failed to fetch market analysis:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="p-4 text-slate-300">Loading market analysis...</div>;
  if (error) return <div className="p-4 text-red-400">{error}</div>;
  if (!market) return null;

  const volatilityColor = market.market_volatility > 0.35 ? 'text-red-400' : 'text-green-400';
  const riskColor = market.risk_level > 0.6 ? 'text-red-400' : 'text-yellow-400';

  return (
    <div className="section-card p-6 space-y-4">
      <h3 className="text-lg font-semibold text-white">🤖 Market Analysis</h3>
      
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg bg-slate-950/80 p-4">
          <p className="text-xs uppercase text-slate-400">ETH Price</p>
          <p className="mt-2 text-2xl font-bold text-white">${market.eth_price.toLocaleString()}</p>
        </div>

        <div className="rounded-lg bg-slate-950/80 p-4">
          <p className="text-xs uppercase text-slate-400">Volatility</p>
          <p className={`mt-2 text-2xl font-bold ${volatilityColor}`}>{(market.market_volatility * 100).toFixed(1)}%</p>
        </div>

        <div className="rounded-lg bg-slate-950/80 p-4">
          <p className="text-xs uppercase text-slate-400">Market</p>
          <p className="mt-2 text-2xl font-bold text-white capitalize">{market.market_condition}</p>
        </div>

        <div className="rounded-lg bg-slate-950/80 p-4">
          <p className="text-xs uppercase text-slate-400">Risk Level</p>
          <p className={`mt-2 text-2xl font-bold ${riskColor}`}>{(market.risk_level * 100).toFixed(0)}%</p>
        </div>
      </div>

      <div className="rounded-lg bg-slate-950/80 p-4">
        <p className="text-sm font-semibold text-white mb-3">Current APY</p>
        <div className="grid gap-2 sm:grid-cols-3">
          <div>
            <p className="text-xs text-slate-400">Staking</p>
            <p className="text-lg font-semibold text-emerald-400">{market.apy_data.staking.toFixed(2)}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Lending</p>
            <p className="text-lg font-semibold text-blue-400">{market.apy_data.lending.toFixed(2)}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">LP</p>
            <p className="text-lg font-semibold text-purple-400">{market.apy_data.lp.toFixed(2)}%</p>
          </div>
        </div>
      </div>
    </div>
  );
}
