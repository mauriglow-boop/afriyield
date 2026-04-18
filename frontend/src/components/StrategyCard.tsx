import type { StrategyCard as StrategyCardType } from '../types';

interface Props {
  strategy: StrategyCardType;
}

export function StrategyCard({ strategy }: Props) {
  return (
    <div className="section-card p-6 transition hover:-translate-y-1 hover:shadow-glass">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-semibold text-white">{strategy.name}</h3>
          <p className="mt-2 text-sm text-slate-400">{strategy.description}</p>
        </div>
        <div className="rounded-3xl bg-slate-900/90 px-4 py-2 text-sm font-semibold text-slate-200">
          {strategy.risk_level}
        </div>
      </div>
      <div className="mt-6 grid gap-3 sm:grid-cols-3">
        <div className="rounded-3xl bg-slate-950/80 p-4 text-sm text-slate-300">
          <p className="text-xs uppercase tracking-[0.24em] text-slate-500">APY</p>
          <p className="mt-2 text-2xl font-semibold text-white">{strategy.apy}%</p>
        </div>
        <div className="rounded-3xl bg-slate-950/80 p-4 text-sm text-slate-300">
          <p className="text-xs uppercase tracking-[0.24em] text-slate-500">Allocation</p>
          <p className="mt-2 text-sm text-slate-100">Staking {strategy.allocation.staking}%</p>
          <p className="text-sm text-slate-100">Lending {strategy.allocation.lending}%</p>
        </div>
        <div className="rounded-3xl bg-slate-950/80 p-4 text-sm text-slate-300">
          <p className="text-xs uppercase tracking-[0.24em] text-slate-500">Protocols</p>
          <p className="mt-2 text-sm text-slate-100">{strategy.protocols.join(' • ')}</p>
        </div>
      </div>
    </div>
  );
}
