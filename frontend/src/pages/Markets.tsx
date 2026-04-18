import { useEffect, useState } from 'react';
import { apiService } from '../services/api';

interface MarketAsset {
  id: string;
  symbol: string;
  name: string;
  price: number;
  price_change_24h: number;
  volume_24h: number;
  market_cap: number;
  apy: number;
  available: number;
}

export function Markets() {
  const [markets, setMarkets] = useState<MarketAsset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadMarkets = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await apiService.getStrategies();
      const strategyData = response.data?.results || response.data || [];
      
      if (!strategyData || (Array.isArray(strategyData) && strategyData.length === 0)) {
        setError('No market data available. Please try again.');
        setMarkets([]);
        return;
      }

      const mapped = strategyData.map((item: any) => ({
        id: item.id,
        symbol: item.name ? item.name.split(' ').map((part: string) => part[0]).join('').toUpperCase() : 'STR',
        name: item.name || 'Strategy',
        price: Number(item.current_apy ?? 0) || 0,
        price_change_24h: Number(item.sharpe_ratio ?? 0),
        volume_24h: Number(item.tvl ?? 0),
        market_cap: Number(item.tvl ?? 0),
        apy: Number(item.current_apy ?? 0),
        available: Number(item.tvl ?? 0) || 0,
      }));
      setMarkets(mapped);
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.message || 'Unable to load market data. Please check your connection.';
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMarkets();
  }, []);

  return (
    <section className="space-y-6">
      <div className="section-card p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Markets</p>
            <h1 className="mt-3 text-3xl font-semibold text-white">On-chain asset flow</h1>
          </div>
          <button 
            onClick={loadMarkets}
            disabled={loading}
            className="rounded-3xl bg-gold px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-emerald/90 disabled:opacity-50 disabled:cursor-not-allowed">
            {loading ? 'Loading...' : 'Refresh market data'}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="section-card p-10 text-center text-slate-200">Loading market assets...</div>
      ) : error ? (
        <div className="section-card p-10 text-center">
          <div className="mb-4">
            <h3 className="font-semibold text-rose-300 mb-2">Unable to load market data</h3>
            <p className="text-slate-300 text-sm mb-4">{error}</p>
          </div>
          <div className="bg-slate-800/50 rounded-lg p-4 mb-6 text-left text-sm text-slate-300">
            <p className="font-medium mb-2">What you can try:</p>
            <ul className="space-y-1 list-disc list-inside">
              <li>Check your internet connection</li>
              <li>Refresh the page</li>
              <li>Clear your browser cache</li>
              <li>Try again in a few moments</li>
            </ul>
          </div>
          <button 
            onClick={loadMarkets}
            className="rounded-lg bg-rose-600 hover:bg-rose-700 px-6 py-2 text-sm font-medium text-white transition">
            Try Again
          </button>
        </div>
      ) : (
        <div className="section-card overflow-hidden border border-white/10 p-0 shadow-glass">
          <table className="min-w-full border-collapse text-left text-sm text-slate-200">
            <thead className="border-b border-white/10 bg-slate-950/90 text-slate-400">
              <tr>
                <th className="px-6 py-4">Asset</th>
                <th className="px-6 py-4">Price</th>
                <th className="px-6 py-4">24h</th>
                <th className="px-6 py-4">Volume</th>
                <th className="px-6 py-4">APY</th>
              </tr>
            </thead>
            <tbody>
              {markets.map((asset) => (
                <tr key={asset.id} className="border-b border-white/5 hover:bg-white/5">
                  <td className="px-6 py-4">
                    <div className="font-semibold text-white">{asset.symbol}</div>
                    <div className="text-xs text-slate-500">{asset.name}</div>
                  </td>
                  <td className="px-6 py-4">${asset.price.toFixed(2)}</td>
                  <td className={`px-6 py-4 ${asset.price_change_24h >= 0 ? 'text-emerald-300' : 'text-rose-300'}`}>
                    {asset.price_change_24h.toFixed(2)}%
                  </td>
                  <td className="px-6 py-4">${asset.volume_24h.toLocaleString()}</td>
                  <td className="px-6 py-4">{asset.apy.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
