import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useNotificationHelpers } from '../components/Notifications';
import { Mail, Lock, Wallet, ArrowRight } from 'lucide-react';
import { Button } from '../components/Forms';

export function Login() {
  const [email, setEmail] = useState('demo@afriyield.io');
  const [password, setPassword] = useState('demo123456');
  const [username, setUsername] = useState('');
  const [ethereumAddress, setEthereumAddress] = useState('0x742d35Cc6634C0532925a3b844Bc157e5B88gD7Z');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [loading, setLoading] = useState(false);
  const [isSignup, setIsSignup] = useState(false);
  const navigate = useNavigate();
  const { success, error: notifyError } = useNotificationHelpers();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (isSignup) {
        // Register
        const response = await apiService.register({
          email,
          username,
          password,
          ethereum_address: ethereumAddress,
          phone_number: phoneNumber,
        });

        if (response.data.token) {
          localStorage.setItem('afriToken', response.data.token);
          localStorage.setItem('afriUser', JSON.stringify(response.data.user));
          success(`Welcome, ${username}!`, 'Account created successfully');
          navigate('/app/wallet');
        }
      } else {
        // Login
        const credentials: { email?: string; username?: string; password: string } = { password };
        if (username.trim()) {
          credentials.username = username.trim();
        }
        if (email.trim()) {
          credentials.email = email.trim();
        }

        const response = await apiService.login(credentials);

        if (response.data.token) {
          localStorage.setItem('afriToken', response.data.token);
          localStorage.setItem('afriUser', JSON.stringify(response.data.user));
          success(`Welcome back!`);
          navigate('/app/wallet');
        }
      }
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.response?.data?.error || err.message || 'Authentication failed';
      notifyError('Authentication Error', errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-afri bg-afri-gradient text-slate-100">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,_rgba(251,191,36,0.16),_transparent_25%),radial-gradient(circle_at_bottom_right,_rgba(16,185,129,0.12),_transparent_25%)] pointer-events-none"></div>

      <div className="relative w-full max-w-md mx-4">
        {/* Logo Section */}
        <div className="mb-8 text-center">
          <div className="inline-flex items-center gap-3 mb-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-gold to-emerald">
              <span className="text-lg font-bold text-slate-950">A</span>
            </div>
            <div>
              <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Welcome to</p>
              <h1 className="text-2xl font-semibold text-white">AfriYield</h1>
            </div>
          </div>
          <p className="text-slate-400 text-sm">
            {isSignup ? 'Create your account to get started' : 'Sign in to your African Web3 finance hub'}
          </p>
        </div>

        {/* Form */}
        <form
          onSubmit={handleSubmit}
          className="section-card space-y-6 p-6"
        >
          {isSignup && (
            <div>
              <label className="block text-sm font-medium text-slate-200 mb-2">
                Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Choose a username"
                className="w-full rounded-lg border border-white/10 bg-slate-900/50 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-gold/60 focus:outline-none focus:ring-2 focus:ring-gold/20"
                required
              />
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-slate-200 mb-2 flex items-center gap-2">
              <Mail className="w-4 h-4" />
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="your@email.com"
              className="w-full rounded-lg border border-white/10 bg-slate-900/50 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-gold/60 focus:outline-none focus:ring-2 focus:ring-gold/20"
              required
            />
          </div>

          {isSignup && (
            <div>
              <label className="block text-sm font-medium text-slate-200 mb-2">
                📱 Phone Number (for M-Pesa)
              </label>
              <input
                type="tel"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="+254712345678"
                className="w-full rounded-lg border border-white/10 bg-slate-900/50 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-gold/60 focus:outline-none focus:ring-2 focus:ring-gold/20"
              />
              <p className="text-xs text-slate-500 mt-1">
                Optional but required for M-Pesa deposits
              </p>
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-slate-200 mb-2 flex items-center gap-2">
              <Lock className="w-4 h-4" />
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-lg border border-white/10 bg-slate-900/50 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-gold/60 focus:outline-none focus:ring-2 focus:ring-gold/20"
              required
              minLength={6}
            />
          </div>

          {isSignup && (
            <div>
              <label className="block text-sm font-medium text-slate-200 mb-2 flex items-center gap-2">
                <Wallet className="w-4 h-4" />
                Ethereum Address
              </label>
              <input
                type="text"
                value={ethereumAddress}
                onChange={(e) => setEthereumAddress(e.target.value)}
                placeholder="0x742d35Cc6634C0532925a3b844Bc157e5B88gD7Z"
                className="w-full rounded-lg border border-white/10 bg-slate-900/50 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-gold/60 focus:outline-none focus:ring-2 focus:ring-gold/20 font-mono text-xs"
                required
              />
              <p className="text-xs text-slate-400 mt-2">Your Ethereum wallet address for transactions</p>
            </div>
          )}

          <Button
            type="submit"
            disabled={loading}
            className="w-full bg-gradient-to-r from-gold to-emerald hover:from-gold/90 hover:to-emerald/90 flex items-center justify-center gap-2"
          >
            {loading ? 'Please wait...' : isSignup ? 'Create Account' : 'Sign In'}
            <ArrowRight className="w-4 h-4" />
          </Button>

          <button
            type="button"
            onClick={() => {
              setIsSignup((prev) => {
                if (prev) {
                  setUsername('');
                }
                return !prev;
              });
            }}
            className="w-full text-sm text-slate-400 hover:text-slate-200 transition"
          >
            {isSignup ? 'Already have an account? Sign in' : "Don't have an account? Sign up"}
          </button>
        </form>

        {/* Demo Info */}
        <div className="mt-6 p-4 rounded-lg bg-blue-500/10 border border-blue-500/20">
          <p className="text-xs text-blue-300">
            <strong>Demo Mode:</strong> Use email: demo@afriyield.io, password: demo123456 to test
          </p>
        </div>

        {/* Features */}
        <div className="mt-8 grid gap-4">
          {[
            { icon: '🌍', title: 'African-First Design', desc: 'Built for the African DeFi ecosystem' },
            { icon: '📊', title: 'Yield Optimization', desc: 'Maximize returns across protocols' },
            { icon: '🔐', title: 'Secure & Private', desc: 'Full control over your assets' },
          ].map((feature) => (
            <div key={feature.title} className="flex gap-3 text-sm">
              <span className="text-lg">{feature.icon}</span>
              <div>
                <p className="font-medium text-white">{feature.title}</p>
                <p className="text-xs text-slate-400">{feature.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
