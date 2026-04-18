import { useState, useEffect } from 'react';
import { apiService } from '../services/api';

interface AIRecommendation {
  allocation: {
    staking: number;
    lending: number;
    lp: number;
  };
  action: string;
  reasoning: string;
  confidence: number;
  apy_projection: {
    staking: number;
    lending: number;
    lp: number;
  };
}

interface Props {
  riskProfile?: string;
  currentAllocation?: {
    staking: number;
    lending: number;
    lp: number;
  };
  onRebalanceClick?: () => void;
}

export function AIRecommendationPanel({ riskProfile = 'balanced', currentAllocation, onRebalanceClick }: Props) {
  const [recommendation, setRecommendation] = useState<AIRecommendation | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchRecommendation();
  }, [riskProfile]);

  const fetchRecommendation = async () => {
    try {
      setLoading(true);
      const response = await apiService.getAIRecommendation();
      setRecommendation(response.data.recommendation ?? response.data);
      setError('');
    } catch (err) {
      setError('Failed to fetch AI recommendation');
      console.error('Failed to fetch AI recommendation:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="p-4 text-slate-300">🤖 Analyzing market...</div>;
  if (error) return <div className="p-4 text-red-400">{error}</div>;
  if (!recommendation) return null;

  const needsRebalance = currentAllocation && (
    Math.abs(currentAllocation.staking - recommendation.allocation.staking) > 0.05 ||
    Math.abs(currentAllocation.lending - recommendation.allocation.lending) > 0.05 ||
    Math.abs(currentAllocation.lp - recommendation.allocation.lp) > 0.05
  );

  const confidenceColor = 
    recommendation.confidence > 0.85 ? 'text-green-400' :
    recommendation.confidence > 0.7 ? 'text-yellow-400' :
    'text-orange-400';

  return (
    <div className="section-card p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-white">💡 AI Recommendation</h3>
        <span className={`text-sm font-semibold ${confidenceColor}`}>
          Confidence: {(recommendation.confidence * 100).toFixed(0)}%
        </span>
      </div>

      <p className="text-sm text-slate-300 italic">{recommendation.reasoning}</p>

      <div className="rounded-lg bg-slate-950/80 p-4">
        <p className="text-sm font-semibold text-white mb-3">Recommended Allocation</p>
        
        <div className="space-y-3">
          <AllocationBar
            label="Staking"
            percentage={recommendation.allocation.staking * 100}
            apy={recommendation.apy_projection.staking}
            current={currentAllocation?.staking}
            color="bg-emerald-500"
          />
          <AllocationBar
            label="Lending"
            percentage={recommendation.allocation.lending * 100}
            apy={recommendation.apy_projection.lending}
            current={currentAllocation?.lending}
            color="bg-blue-500"
          />
          <AllocationBar
            label="LP"
            percentage={recommendation.allocation.lp * 100}
            apy={recommendation.apy_projection.lp}
            current={currentAllocation?.lp}
            color="bg-purple-500"
          />
        </div>
      </div>

      {recommendation.action === 'REBALANCE' && (
        <div className="rounded-lg bg-yellow-500/10 border border-yellow-500/30 p-4">
          <p className="text-sm text-yellow-400 font-semibold">⚠️ Rebalance Recommended</p>
          <p className="text-xs text-yellow-300 mt-1">Market conditions suggest adjusting your allocation</p>
        </div>
      )}

      {needsRebalance && (
        <button
          onClick={onRebalanceClick}
          className="w-full rounded-lg bg-emerald px-4 py-2 font-semibold text-slate-950 hover:bg-emerald/90 transition"
        >
          💰 Auto-Rebalance Now
        </button>
      )}

      <button
        onClick={fetchRecommendation}
        className="w-full rounded-lg border border-slate-600 px-4 py-2 font-semibold text-slate-300 hover:text-white hover:border-slate-400 transition"
      >
        🔄 Refresh Analysis
      </button>
    </div>
  );
}

interface BarProps {
  label: string;
  percentage: number;
  apy: number;
  current?: number;
  color: string;
}

function AllocationBar({ label, percentage, apy, current, color }: BarProps) {
  const diff = current ? percentage - (current * 100) : 0;
  const diffColor = diff > 0 ? 'text-green-400' : diff < 0 ? 'text-red-400' : 'text-slate-400';

  return (
    <div>
      <div className="flex justify-between items-center mb-2">
        <span className="text-sm text-slate-300">{label}</span>
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-white">{percentage.toFixed(1)}%</span>
          {diff !== 0 && (
            <span className={`text-xs ${diffColor}`}>
              {diff > 0 ? '+' : ''}{diff.toFixed(1)}%
            </span>
          )}
          <span className="text-xs text-slate-500">{apy.toFixed(2)}% APY</span>
        </div>
      </div>
      <div className="h-2 bg-slate-900 rounded-full overflow-hidden">
        <div
          className={`h-full ${color} transition-all`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}
