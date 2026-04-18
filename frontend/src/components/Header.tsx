import { Bell, Search, Sparkles, TrendingUp, Zap, ArrowRightLeft, X } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { WalletConnect } from './WalletConnect';
import { Logo } from './Logo';

interface SearchResult {
  title: string;
  description: string;
  path: string;
  icon: React.ReactNode;
  category: string;
}

export function Header() {
  const [searchQuery, setSearchQuery] = useState('');
  const [showResults, setShowResults] = useState(false);
  const navigate = useNavigate();

  const searchItems: SearchResult[] = [
    // Assets
    { title: 'Assets', description: 'View your token balances and holdings', path: '/app/wallet', icon: <TrendingUp className="w-4 h-4" />, category: 'Assets' },
    { title: 'Wallet', description: 'Manage your connected wallet', path: '/app/wallet', icon: <TrendingUp className="w-4 h-4" />, category: 'Assets' },
    { title: 'Tokens', description: 'Explore available tokens', path: '/app/wallet', icon: <TrendingUp className="w-4 h-4" />, category: 'Assets' },
    
    // Strategies
    { title: 'Strategies', description: 'View investment strategies', path: '/app/strategies', icon: <Zap className="w-4 h-4" />, category: 'Strategies' },
    { title: 'Staking', description: 'Stake tokens to earn yield', path: '/app/strategies', icon: <Zap className="w-4 h-4" />, category: 'Strategies' },
    { title: 'Lending', description: 'Lend assets and earn interest', path: '/app/strategies', icon: <Zap className="w-4 h-4" />, category: 'Strategies' },
    { title: 'Yield Farming', description: 'Provide liquidity and earn rewards', path: '/app/strategies', icon: <Zap className="w-4 h-4" />, category: 'Strategies' },
    
    // Transactions
    { title: 'Transactions', description: 'View transaction history', path: '/app/portfolio', icon: <ArrowRightLeft className="w-4 h-4" />, category: 'Transactions' },
    { title: 'Deposit', description: 'Add funds to your account', path: '/app/defi', icon: <ArrowRightLeft className="w-4 h-4" />, category: 'Transactions' },
    { title: 'Withdraw', description: 'Withdraw funds from your account', path: '/app/defi', icon: <ArrowRightLeft className="w-4 h-4" />, category: 'Transactions' },
    { title: 'Transfer', description: 'Send funds to another address', path: '/app/wallet', icon: <ArrowRightLeft className="w-4 h-4" />, category: 'Transactions' },
    
    // General
    { title: 'DeFi', description: 'Access decentralized finance protocols', path: '/app/defi', icon: <Sparkles className="w-4 h-4" />, category: 'DeFi' },
    { title: 'Portfolio', description: 'View your portfolio overview', path: '/app/portfolio', icon: <TrendingUp className="w-4 h-4" />, category: 'Portfolio' },
  ];

  const filteredResults = searchQuery.trim()
    ? searchItems.filter(item =>
        item.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        item.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
        item.category.toLowerCase().includes(searchQuery.toLowerCase())
      ).slice(0, 5)
    : [];

  const handleSelectResult = (path: string) => {
    navigate(path);
    setSearchQuery('');
    setShowResults(false);
  };

  return (
    <div className="mb-6 flex flex-col gap-4 rounded-3xl border border-white/10 bg-slate-950/80 p-5 shadow-glass backdrop-blur-xl sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-4">
        <Logo size="lg" />
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-slate-400">Live Web3 Experience</p>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h2 className="text-3xl font-semibold text-white">AfriYield Hub</h2>
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald/10 px-3 py-1 text-sm font-medium text-emerald-300">
            <Sparkles className="h-4 w-4" /> Low fees & African DeFi
          </span>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative w-full max-w-sm">
          <Search className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input
            className="w-full rounded-3xl border border-white/10 bg-slate-900/85 py-3 pl-11 pr-4 text-sm text-slate-100 outline-none transition focus:border-gold/60 focus:ring-2 focus:ring-gold/20"
            placeholder="Search assets, strategies, transactions"
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setShowResults(true);
            }}
            onFocus={() => setShowResults(true)}
          />

          {/* Search Results Dropdown */}
          {showResults && (
            <>
              {/* Backdrop */}
              <div
                className="fixed inset-0 z-[190]"
                onClick={() => setShowResults(false)}
              />

              {/* Results Container */}
              <div className="absolute top-full left-0 right-0 mt-2 max-h-80 overflow-y-auto rounded-lg border border-slate-700 bg-slate-900 shadow-2xl z-[200]">
                {filteredResults.length > 0 ? (
                  <div className="divide-y divide-slate-700">
                    {filteredResults.map((result, idx) => (
                      <button
                        key={idx}
                        onClick={() => handleSelectResult(result.path)}
                        className="w-full px-4 py-3 text-left hover:bg-slate-800 transition flex items-start gap-3 group"
                      >
                        <div className="mt-1 text-slate-400 group-hover:text-emerald-400 transition">
                          {result.icon}
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-white group-hover:text-emerald-400 transition">
                            {result.title}
                          </p>
                          <p className="text-xs text-slate-400">{result.description}</p>
                          <p className="text-xs text-slate-500 mt-1">{result.category}</p>
                        </div>
                      </button>
                    ))}
                  </div>
                ) : searchQuery.trim() ? (
                  <div className="px-4 py-6 text-center text-sm text-slate-400">
                    No results found for "{searchQuery}"
                  </div>
                ) : (
                  <div className="px-4 py-6">
                    <p className="text-xs font-medium text-slate-400 mb-3">Popular searches:</p>
                    <div className="space-y-2">
                      {['Assets', 'Strategies', 'Transactions', 'DeFi', 'Portfolio'].map((term) => (
                        <button
                          key={term}
                          onClick={() => setSearchQuery(term)}
                          className="w-full text-left px-3 py-2 text-sm text-slate-300 hover:text-white hover:bg-slate-800 rounded transition"
                        >
                          {term}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
        <button className="inline-flex items-center gap-2 rounded-3xl bg-white/5 px-5 py-3 text-sm font-medium text-slate-100 transition hover:bg-white/10">
          <Bell className="h-4 w-4" /> Alerts
        </button>
        <WalletConnect />
      </div>
    </div>
  );
}
