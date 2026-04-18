import { useState } from 'react';
import { useNotificationHelpers } from '../components/Notifications';
import { apiService } from '../services/api';

interface RebalanceSignal {
  should_rebalance: boolean;
  signal: {
    target_allocation: {
      staking: number;
      lending: number;
      lp: number;
    };
    current_allocation: {
      staking: number;
      lending: number;
      lp: number;
    };
    reason: string;
    confidence: number;
  };
}

export function AIAutoRebalance() {
  const [signal, setSignal] = useState<RebalanceSignal | null>(null);
  const [loading, setLoading] = useState(false);
  const [executing, setExecuting] = useState(false);
  const { success, error: notifyError } = useNotificationHelpers();

  const checkRebalance = async () => {
    try {
      setLoading(true);
      const response = await apiService.checkAIAutoRebalance();
      setSignal(response.data);
    } catch (err) {
      notifyError('Check Failed', 'Could not check rebalance conditions');
      console.error('Failed to check AI rebalance:', err);
    } finally {
      setLoading(false);
    }
  };

  const executeRebalance = async () => {
    try {
      setExecuting(true);
      const response = await apiService.executeAIAutoRebalance();
      const data = response.data;

      success(
        '✅ Portfolio Rebalanced',
        `Portfolio auto-rebalanced to ${(data.new_allocation.staking * 100).toFixed(0)}% staking, ${(data.new_allocation.lending * 100).toFixed(0)}% lending, ${(data.new_allocation.lp * 100).toFixed(0)}% LP`
      );

      setSignal(null);
      setTimeout(checkRebalance, 2000);
    } catch (err: any) {
      const message = err?.response?.data?.message || 'Failed to execute rebalance';
      notifyError('Rebalance Failed', message);
      console.error('Failed to execute AI rebalance:', err);
    } finally {
      setExecuting(false);
    }
  };

  if (!signal) {
    return (
      <button
        onClick={checkRebalance}
        disabled={loading}
        className="w-full rounded-lg bg-slate-700 px-4 py-2 font-semibold text-white hover:bg-slate-600 disabled:opacity-50 transition"
      >
        {loading ? '🔄 Checking...' : '⚖️ Check AI Rebalance'}
      </button>
    );
  }

  if (!signal.should_rebalance) {
    return (
      <div className="rounded-lg bg-green-500/10 border border-green-500/30 p-4">
        <p className="text-sm text-green-400 font-semibold">✅ Portfolio Optimized</p>
        <p className="text-xs text-green-300 mt-1">Your allocation is within optimal range</p>
        <button
          onClick={() => setSignal(null)}
          className="mt-3 w-full rounded border border-green-500/30 px-3 py-1 text-xs font-semibold text-green-400 hover:bg-green-500/10 transition"
        >
          Close
        </button>
      </div>
    );
  }

  const { target_allocation, current_allocation, reason, confidence } = signal.signal;

  return (
    <div className="section-card p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white">⚖️ Rebalance Available</h3>
        <span className="text-sm font-semibold text-blue-400">
          Confidence: {(confidence * 100).toFixed(0)}%
        </span>
      </div>

      <p className="text-sm text-slate-300">{reason}</p>

      {/* Comparison Table */}
      <div className="overflow-hidden rounded-lg border border-slate-700">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-700 bg-slate-950/50">
              <th className="px-4 py-2 text-left text-slate-300">Asset</th>
              <th className="px-4 py-2 text-right text-slate-300">Current</th>
              <th className="px-4 py-2 text-right text-slate-300">Target</th>
              <th className="px-4 py-2 text-right text-slate-300">Change</th>
            </tr>
          </thead>
          <tbody>
            {[
              { label: 'Staking', key: 'staking' },
              { label: 'Lending', key: 'lending' },
              { label: 'LP', key: 'lp' }
            ].map((asset) => {
              const current = current_allocation[asset.key as keyof typeof current_allocation];
              const target = target_allocation[asset.key as keyof typeof target_allocation];
              const change = target - current;
              
              return (
                <tr key={asset.key} className="border-b border-slate-700 hover:bg-slate-950/50">
                  <td className="px-4 py-2 font-medium text-white">{asset.label}</td>
                  <td className="px-4 py-2 text-right text-slate-300">{(current * 100).toFixed(1)}%</td>
                  <td className="px-4 py-2 text-right text-emerald-400">{(target * 100).toFixed(1)}%</td>
                  <td className={`px-4 py-2 text-right font-semibold ${change > 0 ? 'text-green-400' : change < 0 ? 'text-red-400' : 'text-slate-400'}`}>
                    {change > 0 ? '+' : ''}{(change * 100).toFixed(1)}%
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="flex gap-2">
        <button
          onClick={executeRebalance}
          disabled={executing}
          className="flex-1 rounded-lg bg-emerald px-4 py-2 font-semibold text-slate-950 hover:bg-emerald/90 disabled:opacity-50 transition"
        >
          {executing ? '⏳ Executing...' : '💰 Execute Rebalance'}
        </button>
        <button
          onClick={() => setSignal(null)}
          className="flex-1 rounded-lg border border-slate-600 px-4 py-2 font-semibold text-slate-300 hover:border-slate-400 transition"
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
