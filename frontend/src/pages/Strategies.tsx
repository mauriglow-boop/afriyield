import { useEffect, useState } from 'react';
import { apiService } from '../services/api';
import { StrategyCard } from '../components/StrategyCard';

interface StrategyCardType {
  id: string;
  name: string;
  description: string;
  apy: number;
  risk_level: string;
  allocation: { staking: number; lending: number; lp: number };
  protocols: string[];
}

interface BackendStrategy {
  id: number;
  name: string;
  strategy_type: string;
  description: string;
  current_apy: string;
  tvl: string;
  risk_level: string;
  sharpe_ratio: string;
}

export function Strategies() {
  const [strategies, setStrategies] = useState<StrategyCardType[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadStrategies() {
      setLoading(true);
      try {
        const response = await apiService.getStrategies();
        const strategiesData = (response.data?.results || response.data || []) as BackendStrategy[];
        
        // Transform backend data to match component expectations
        const transformedStrategies: StrategyCardType[] = strategiesData.map(strategy => ({
          id: String(strategy.id),
          name: strategy.name,
          description: strategy.description,
          apy: parseFloat(strategy.current_apy),
          risk_level: strategy.risk_level,
          allocation: {
            staking: 40,
            lending: 35,
            lp: 25
          },
          protocols: [strategy.strategy_type.replace(/_/g, ' ').toUpperCase()]
        }));
        
        setStrategies(transformedStrategies);
      } catch (err) {
        setError('Unable to load strategy data.');
      } finally {
        setLoading(false);
      }
    }

    loadStrategies();
  }, []);

  return (
    <section className="space-y-6">
      <div className="section-card p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Strategies</p>
            <h1 className="mt-3 text-3xl font-semibold text-white">Build yield with purpose</h1>
          </div>
          <button className="rounded-3xl bg-coral px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-coral/90">
            New strategy
          </button>
        </div>
      </div>

      {loading ? (
        <div className="section-card p-10 text-center text-slate-200">Loading strategy options...</div>
      ) : error ? (
        <div className="section-card p-10 text-center text-rose-300">{error}</div>
      ) : (
        <div className="grid gap-6 xl:grid-cols-3">
          {strategies.map((strategy) => (
            <StrategyCard key={strategy.id} strategy={strategy} />
          ))}
        </div>
      )}
    </section>
  );
}
