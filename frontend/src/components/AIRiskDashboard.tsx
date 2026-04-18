import { useState, useEffect } from 'react';
import { apiService } from '../services/api';

interface RiskAssessment {
  portfolio_risk_score: number;
  liquidation_risk: number;
  concentration_risk: number;
  market_condition_risk: number;
  recommendations: Array<{
    action: string;
    description: string;
    impact: string;
  }>;
}

export function AIRiskDashboard() {
  const [assessment, setAssessment] = useState<RiskAssessment | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchRiskAssessment();
    const interval = setInterval(fetchRiskAssessment, 600000); // Every 10 minutes
    return () => clearInterval(interval);
  }, []);

  const fetchRiskAssessment = async () => {
    try {
      const response = await apiService.getAIRiskAssessment();
      setAssessment(response.data.assessment ?? response.data);
      setError('');
    } catch (err) {
      setError('Failed to fetch risk assessment');
      console.error('Failed to fetch risk assessment:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="p-4 text-slate-300">Assessing portfolio risk...</div>;
  if (error) return <div className="p-4 text-red-400">{error}</div>;
  if (!assessment) return null;

  const getRiskColor = (score: number) => {
    if (score < 0.3) return 'text-green-400';
    if (score < 0.6) return 'text-yellow-400';
    return 'text-red-400';
  };

  const getRiskBgColor = (score: number) => {
    if (score < 0.3) return 'bg-green-500/10 border-green-500/30';
    if (score < 0.6) return 'bg-yellow-500/10 border-yellow-500/30';
    return 'bg-red-500/10 border-red-500/30';
  };

  return (
    <div className="section-card p-6 space-y-6">
      <h3 className="text-lg font-semibold text-white">🎯 Risk Assessment</h3>

      {/* Overall Risk Score */}
      <div className={`rounded-lg border p-4 ${getRiskBgColor(assessment.portfolio_risk_score)}`}>
        <div className="flex items-center justify-between mb-3">
          <p className="text-sm font-semibold text-white">Portfolio Risk Score</p>
          <p className={`text-2xl font-bold ${getRiskColor(assessment.portfolio_risk_score)}`}>
            {(assessment.portfolio_risk_score * 100).toFixed(0)}%
          </p>
        </div>
        <div className="h-2 bg-slate-900 rounded-full overflow-hidden">
          <div
            className={`h-full ${assessment.portfolio_risk_score < 0.3 ? 'bg-green-500' : assessment.portfolio_risk_score < 0.6 ? 'bg-yellow-500' : 'bg-red-500'}`}
            style={{ width: `${Math.min(assessment.portfolio_risk_score * 100, 100)}%` }}
          />
        </div>
      </div>

      {/* Risk Components */}
      <div className="grid gap-4 sm:grid-cols-3">
        <RiskCard
          label="Concentration"
          score={assessment.concentration_risk}
          description="Overexposure to single assets"
        />
        <RiskCard
          label="Liquidation"
          score={assessment.liquidation_risk}
          description="Protocol safety margin"
        />
        <RiskCard
          label="Market Condition"
          score={assessment.market_condition_risk}
          description="Current market volatility"
        />
      </div>

      {/* Recommendations */}
      {assessment.recommendations.length > 0 && (
        <div className="space-y-3">
          <p className="text-sm font-semibold text-white">Recommended Actions</p>
          <div className="space-y-2">
            {assessment.recommendations.map((rec, idx) => (
              <div key={idx} className="rounded-lg bg-slate-950/80 p-3">
                <div className="flex items-start gap-3">
                  <span className="text-xl mt-1">
                    {rec.impact === 'RISK_REDUCTION' ? '✅' : '⚠️'}
                  </span>
                  <div className="flex-1">
                    <p className="text-sm font-semibold text-white">{rec.action}</p>
                    <p className="text-xs text-slate-400 mt-1">{rec.description}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <button
        onClick={fetchRiskAssessment}
        className="w-full rounded-lg border border-slate-600 px-4 py-2 font-semibold text-slate-300 hover:text-white hover:border-slate-400 transition"
      >
        🔄 Re-assess Risk
      </button>
    </div>
  );
}

interface CardProps {
  label: string;
  score: number;
  description: string;
}

function RiskCard({ label, score, description }: CardProps) {
  const color = score < 0.3 ? 'text-green-400' : score < 0.6 ? 'text-yellow-400' : 'text-red-400';
  
  return (
    <div className="rounded-lg bg-slate-950/80 p-4">
      <p className="text-xs uppercase text-slate-400">{label}</p>
      <p className={`mt-2 text-2xl font-bold ${color}`}>{(score * 100).toFixed(0)}%</p>
      <p className="text-xs text-slate-500 mt-2">{description}</p>
    </div>
  );
}
