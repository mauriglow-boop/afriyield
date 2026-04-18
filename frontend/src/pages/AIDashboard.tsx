import { useState, useEffect } from 'react';
import { AIMarketAnalyzer } from '../components/AIMarketAnalyzer';
import { AIRecommendationPanel } from '../components/AIRecommendationPanel';
import { AIRiskDashboard } from '../components/AIRiskDashboard';
import { AIAutoRebalance } from '../components/AIAutoRebalance';
import { apiService } from '../services/api';

interface AIEngineStatus {
  status: string;
  mode: string;
  last_update: string;
  market_data_age: number;
}

export function AIDashboard() {
  const [aiStatus, setAiStatus] = useState<AIEngineStatus | null>(null);
  const [portfolioData, setPortfolioData] = useState<any>(null);

  useEffect(() => {
    fetchAIStatus();
    fetchPortfolioData();
    const interval = setInterval(fetchAIStatus, 30000); // Every 30 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchAIStatus = async () => {
    try {
      const response = await apiService.getAIEngineStatus();
      setAiStatus(response.data);
    } catch (err) {
      console.error('Failed to fetch AI status:', err);
    }
  };

  const fetchPortfolioData = async () => {
    try {
      const response = await apiService.getPortfolio();
      setPortfolioData(response.data);
    } catch (err) {
      console.error('Failed to fetch portfolio:', err);
    }
  };

  return (
    <div className="min-h-screen bg-slate-900 pt-20 pb-12">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-white">🤖 AI Engine Dashboard</h1>
          <p className="mt-2 text-slate-400">
            Real-time market analysis, risk assessment, and autonomous portfolio optimization
          </p>
        </div>

        {/* AI Status Bar */}
        {aiStatus && (
          <div className="mb-8 rounded-lg bg-slate-800/50 border border-slate-700 p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className={`h-3 w-3 rounded-full ${aiStatus.status === 'online' ? 'bg-green-500' : 'bg-red-500'}`} />
              <div>
                <p className="text-sm font-semibold text-white">
                  {aiStatus.status === 'online' ? '✅ AI Engine Online' : '⚠️ AI Engine Offline'}
                </p>
                <p className="text-xs text-slate-400">Mode: {aiStatus.mode}</p>
              </div>
            </div>
            <div className="text-right text-xs text-slate-400">
              <p>Last Update: {new Date(aiStatus.last_update).toLocaleTimeString()}</p>
              <p>Data Age: {aiStatus.market_data_age}s</p>
            </div>
          </div>
        )}

        {/* Main Grid */}
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Left Column - Market Analysis */}
          <div className="lg:col-span-1">
            <AIMarketAnalyzer />
          </div>

          {/* Center Column - Recommendation & Risk */}
          <div className="lg:col-span-1 space-y-6">
            <AIRecommendationPanel currentAllocation={portfolioData?.allocation} />
            <AIAutoRebalance />
          </div>

          {/* Right Column - Risk Dashboard */}
          <div className="lg:col-span-1">
            <AIRiskDashboard />
          </div>
        </div>

        {/* Bottom Section - How It Works */}
        <div className="mt-12 rounded-lg bg-slate-800/50 border border-slate-700 p-8">
          <h2 className="text-2xl font-bold text-white mb-6">How AI Powers Your Portfolio</h2>
          
          <div className="grid gap-6 md:grid-cols-4">
            <FeatureCard
              step={1}
              title="Market Analysis"
              description="AI monitors ETH price, volatility, and APY rates across all protocols every 5 minutes"
              icon="📊"
            />
            <FeatureCard
              step={2}
              title="Risk Assessment"
              description="Portfolio concentration, liquidation risk, and market condition risks are continuously evaluated"
              icon="🎯"
            />
            <FeatureCard
              step={3}
              title="Optimization"
              description="AI recommends optimal allocation based on market conditions and your risk profile"
              icon="💡"
            />
            <FeatureCard
              step={4}
              title="Auto-Rebalance"
              description="Execute recommended rebalancing with one click or let AI handle it autonomously"
              icon="⚖️"
            />
          </div>
        </div>

        {/* Background Tasks Info */}
        <div className="mt-8 rounded-lg bg-blue-500/10 border border-blue-500/30 p-6">
          <h3 className="text-lg font-semibold text-blue-300 mb-4">🔄 Autonomous Background Tasks</h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <TaskCard
              title="Market Analysis"
              interval="Every 5 minutes"
              action="Fetch latest volatility, ETH price, APY data"
            />
            <TaskCard
              title="Portfolio Rebalance Check"
              interval="Every 1 hour"
              action="Check if rebalancing needed, auto-execute if confidence >95%"
            />
            <TaskCard
              title="Risk Assessment"
              interval="Every 4 hours"
              action="Evaluate systemic risks, alert if risk level >70%"
            />
            <TaskCard
              title="Daily Report"
              interval="Daily at 00:00 UTC"
              action="Generate performance summary and send to user"
            />
          </div>
        </div>
      </div>
    </div>
  );
}

interface FeatureCardProps {
  step: number;
  title: string;
  description: string;
  icon: string;
}

function FeatureCard({ step, title, description, icon }: FeatureCardProps) {
  return (
    <div className="rounded-lg bg-slate-900/50 border border-slate-700 p-4">
      <div className="mb-3 flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-emerald/20 text-emerald font-bold text-sm">
          {step}
        </div>
        <span className="text-2xl">{icon}</span>
      </div>
      <h3 className="font-semibold text-white mb-2">{title}</h3>
      <p className="text-sm text-slate-400">{description}</p>
    </div>
  );
}

interface TaskCardProps {
  title: string;
  interval: string;
  action: string;
}

function TaskCard({ title, interval, action }: TaskCardProps) {
  return (
    <div className="rounded-lg bg-slate-900/50 p-4 border border-blue-500/20">
      <p className="font-semibold text-white">{title}</p>
      <p className="text-xs text-blue-300 mt-1">⏱️ {interval}</p>
      <p className="text-sm text-slate-400 mt-2">{action}</p>
    </div>
  );
}
