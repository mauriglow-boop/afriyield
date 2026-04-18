import { NavLink } from 'react-router-dom';
import { Home, LayoutDashboard, TrendingUp, Wallet, PieChart, Zap, BarChart3, User } from 'lucide-react';
import { Logo } from './Logo';

const navItems = [
  { label: 'Dashboard', path: '/app/dashboard', icon: LayoutDashboard },
  { label: 'AI Engine', path: '/app/ai-dashboard', icon: BarChart3 },
  { label: 'Markets', path: '/app/markets', icon: TrendingUp },
  { label: 'Portfolio', path: '/app/portfolio', icon: PieChart },
  { label: 'Strategies', path: '/app/strategies', icon: Home },
  { label: 'DeFi', path: '/app/defi', icon: Zap },
  { label: 'Wallet', path: '/app/wallet', icon: Wallet },
  { label: 'Profile', path: '/app/profile', icon: User },
];

export function Sidebar() {
  return (
    <aside className="hidden w-72 flex-none flex-col gap-6 border-r border-white/10 bg-slate-950/80 p-6 backdrop-blur-xl lg:flex">
      <div className="space-y-3">
        <div className="inline-flex items-center gap-3 rounded-3xl bg-gradient-to-r from-gold/25 via-emerald/10 to-coral/20 px-4 py-3 shadow-glass">
          <Logo size="md" />
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-400">AfriYield</p>
            <h1 className="text-xl font-semibold text-white">Web3 dashboard</h1>
          </div>
        </div>

        <p className="text-sm leading-6 text-slate-300">
          A modern African-inspired DeFi interface with private wallet controls, yield analytics, and strategy management.
        </p>
      </div>

      <nav className="space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-3xl px-4 py-3 text-sm font-medium transition relative z-0 ${
                  isActive ? 'bg-gradient-to-r from-gold/20 to-emerald/10 text-white shadow-glass' : 'text-slate-300 hover:bg-white/5 hover:text-white'
                }`
              }
            >
              <Icon className="h-5 w-5" />
              {item.label}
            </NavLink>
          );
        })}
      </nav>

      <div className="mt-auto rounded-3xl border border-white/10 bg-slate-900/70 p-5 shadow-glass">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-400">Community Pulse</p>
        <p className="mt-3 text-sm text-slate-200">Tap into African liquidity flows, yield farming, and social staking trends.</p>
      </div>
    </aside>
  );
}
