import { useEffect, useState } from 'react';
import { apiService } from '../services/api';
import { LoadingCard, ErrorCard } from '../components/Loading';
import { Button } from '../components/Forms';
import { Modal } from '../components/Modal';
import { useNotificationHelpers } from '../components/Notifications';
import { TrendingUp, DollarSign, Shield, Zap, ExternalLink } from 'lucide-react';

interface DeFiProtocol {
  id: string;
  name: string;
  description: string;
  tvl: number;
  apy: number;
  supported_tokens: string[];
}

export function DeFi() {
  const [protocols, setProtocols] = useState<DeFiProtocol[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [modalAction, setModalAction] = useState<'deposit' | 'withdraw' | null>(null);
  const [amount, setAmount] = useState('');
  const [asset, setAsset] = useState('USDC');
  const [paymentMethod, setPaymentMethod] = useState('crypto');
  const [walletAddress, setWalletAddress] = useState('');
  const [modalLoading, setModalLoading] = useState(false);
  const { success, error: notifyError } = useNotificationHelpers();

  useEffect(() => {
    loadProtocols();
  }, []);

  const loadProtocols = async () => {
    setLoading(true);
    try {
      const response = await apiService.getDeFiProtocols();
      setProtocols(response.data.protocols);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load DeFi protocols');
      notifyError('DeFi Error', 'Failed to load protocols');
    } finally {
      setLoading(false);
    }
  };

  const handleProtocolInteraction = (protocolId: string, action: 'deposit' | 'withdraw') => {
    setModalAction(action);
    setShowModal(true);
    setAmount('');
    setAsset('USDC');
    setPaymentMethod('crypto');
    setWalletAddress('');
  };

  const executeTransaction = async () => {
    const token = localStorage.getItem('afriToken');
    if (!token) {
      notifyError(
        'Authentication Required',
        'Kindly connect your wallet to start using this feature',
        {
          label: 'Connect Wallet',
          url: '/wallet'
        }
      );
      setShowModal(false);
      return;
    }

    if (!amount || parseFloat(amount) <= 0) {
      notifyError('Validation Error', 'Please enter a valid amount');
      return;
    }

    setModalLoading(true);
    try {
      if (modalAction === 'deposit') {
        const response = await apiService.deposit({
          amount: parseFloat(amount),
          asset: asset,
          payment_method: paymentMethod
        });
        success('Deposit initiated', `Deposit of ${amount} ${asset} initiated successfully`);
      } else if (modalAction === 'withdraw') {
        if (!walletAddress) {
          notifyError('Validation Error', 'Please enter a wallet address');
          setModalLoading(false);
          return;
        }
        const response = await apiService.withdraw({
          amount: parseFloat(amount),
          asset: asset,
          wallet_address: walletAddress
        });
        success('Withdrawal initiated', `Withdrawal of ${amount} ${asset} initiated successfully`);
      }
      setShowModal(false);
    } catch (err: any) {
      const errorMessage = err.response?.data?.detail || 
                         err.response?.data?.error ||
                         err.response?.data?.amount?.[0] ||
                         err.response?.data?.asset?.[0] ||
                         err.response?.data?.payment_method?.[0] ||
                         err.response?.data?.wallet_address?.[0] ||
                         `Failed to execute ${modalAction}`;

      let action: { label: string; url: string } | undefined;
      if (errorMessage.includes('Authentication') || errorMessage.includes('credentials')) {
        action = {
          label: 'Connect Wallet',
          url: '/wallet'
        };
      }

      notifyError('Transaction Failed', errorMessage, action);
    } finally {
      setModalLoading(false);
    }
  };

  const formatTVL = (tvl: number) => {
    if (tvl >= 1e9) return `$${(tvl / 1e9).toFixed(1)}B`;
    if (tvl >= 1e6) return `$${(tvl / 1e6).toFixed(1)}M`;
    return `$${tvl.toLocaleString()}`;
  };

  const isAuthenticated = !!localStorage.getItem('afriToken');

  if (loading) {
    return (
      <section className="space-y-6">
        <LoadingCard />
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {[...Array(6)].map((_, i) => (
            <LoadingCard key={i} className="h-64" />
          ))}
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="space-y-6">
        <ErrorCard
          title="DeFi Error"
          message={error}
          onRetry={loadProtocols}
        />
      </section>
    );
  }

  return (
    <section className="space-y-6">
      {!isAuthenticated && (
        <div className="rounded-lg border border-yellow-500/30 bg-yellow-500/10 p-4 text-yellow-100">
          <p className="font-semibold">Wallet Connection Required</p>
          <p className="text-sm text-yellow-200 mt-1">
            Please connect your wallet to access deposit and withdrawal features.{' '}
            <a href="/app/wallet" className="underline hover:text-yellow-100">
              Connect Now
            </a>
          </p>
        </div>
      )}

      <div className="section-card p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-400">DeFi</p>
            <h1 className="mt-3 text-3xl font-semibold text-white">Decentralized Finance Hub</h1>
            <p className="mt-2 text-slate-300">
              Access leading DeFi protocols, earn yield, and optimize your portfolio with AfriYield's integrated DeFi suite.
            </p>
          </div>
          <Button onClick={loadProtocols} variant="outline" className="flex items-center gap-2">
            <Zap className="w-4 h-4" />
            Refresh Protocols
          </Button>
        </div>
      </div>

      {/* Quick Deposit Section */}
      {isAuthenticated && (
        <div className="section-card p-6 bg-gradient-to-r from-green-600/10 to-emerald-600/10 border-green-500/20">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-xl font-semibold text-white">Quick Deposit</h2>
              <p className="text-slate-300 mt-1">
                Deposit funds directly into AfriYield Vault for optimized yield farming.
              </p>
            </div>
            <Button
              onClick={() => handleProtocolInteraction('afri_yield', 'deposit')}
              className="bg-green-600 hover:bg-green-700 flex items-center gap-2"
            >
              <DollarSign className="w-4 h-4" />
              Deposit Now
            </Button>
          </div>
        </div>
      )}

      {/* Protocol Stats */}
      <div className="grid gap-6 md:grid-cols-3">
        <div className="section-card p-6">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-500/20 rounded-lg">
              <DollarSign className="w-6 h-6 text-blue-400" />
            </div>
            <div>
              <p className="text-sm text-slate-400">Total TVL</p>
              <p className="text-2xl font-bold text-white">
                {formatTVL(protocols.reduce((sum, p) => sum + p.tvl, 0))}
              </p>
            </div>
          </div>
        </div>

        <div className="section-card p-6">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-green-500/20 rounded-lg">
              <TrendingUp className="w-6 h-6 text-green-400" />
            </div>
            <div>
              <p className="text-sm text-slate-400">Average APY</p>
              <p className="text-2xl font-bold text-white">
                {(protocols.reduce((sum, p) => sum + p.apy, 0) / protocols.length).toFixed(1)}%
              </p>
            </div>
          </div>
        </div>

        <div className="section-card p-6">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-purple-500/20 rounded-lg">
              <Shield className="w-6 h-6 text-purple-400" />
            </div>
            <div>
              <p className="text-sm text-slate-400">Active Protocols</p>
              <p className="text-2xl font-bold text-white">{protocols.length}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Protocols Grid */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {protocols.map((protocol) => (
          <div key={protocol.id} className="section-card p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h3 className="text-lg font-semibold text-white">{protocol.name}</h3>
                <p className="text-sm text-slate-400 mt-1">{protocol.description}</p>
              </div>
              <div className="p-2 bg-slate-800/50 rounded-lg">
                <ExternalLink className="w-4 h-4 text-slate-400" />
              </div>
            </div>

            <div className="space-y-3 mb-6">
              <div className="flex justify-between items-center">
                <span className="text-sm text-slate-400">TVL</span>
                <span className="text-white font-medium">{formatTVL(protocol.tvl)}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-slate-400">APY</span>
                <span className="text-green-400 font-medium">{protocol.apy.toFixed(1)}%</span>
              </div>
              <div>
                <span className="text-sm text-slate-400">Supported Tokens</span>
                <div className="flex flex-wrap gap-1 mt-1">
                  {protocol.supported_tokens.slice(0, 4).map((token) => (
                    <span
                      key={token}
                      className="px-2 py-1 bg-slate-800/50 rounded text-xs text-slate-300"
                    >
                      {token}
                    </span>
                  ))}
                  {protocol.supported_tokens.length > 4 && (
                    <span className="px-2 py-1 bg-slate-800/50 rounded text-xs text-slate-400">
                      +{protocol.supported_tokens.length - 4}
                    </span>
                  )}
                </div>
              </div>
            </div>

            <div className="flex gap-2">
              <Button
                onClick={() => {
                  if (!isAuthenticated) {
                    notifyError('Authentication Required', 'Kindly connect your wallet to start', {
                      label: 'Connect Wallet',
                      url: '/wallet'
                    });
                  } else {
                    handleProtocolInteraction(protocol.id, 'deposit');
                  }
                }}
                disabled={!isAuthenticated}
                className={`flex-1 ${
                  isAuthenticated
                    ? 'bg-green-600 hover:bg-green-700'
                    : 'bg-slate-600 cursor-not-allowed opacity-60'
                }`}
                size="sm"
              >
                {isAuthenticated ? 'Deposit' : 'Connect to Deposit'}
              </Button>
              <Button
                onClick={() => {
                  if (!isAuthenticated) {
                    notifyError('Authentication Required', 'Kindly connect your wallet to start', {
                      label: 'Connect Wallet',
                      url: '/wallet'
                    });
                  } else {
                    handleProtocolInteraction(protocol.id, 'withdraw');
                  }
                }}
                disabled={!isAuthenticated}
                variant="outline"
                className={`flex-1 ${isAuthenticated ? '' : 'opacity-60 cursor-not-allowed'}`}
                size="sm"
              >
                {isAuthenticated ? 'Withdraw' : 'Connect to Withdraw'}
              </Button>
            </div>
          </div>
        ))}
      </div>

      {/* Features Section */}
      <div className="section-card p-6">
        <h2 className="text-xl font-semibold text-white mb-6">DeFi Features</h2>
        <div className="grid gap-6 md:grid-cols-2">
          <div className="p-4 rounded-lg bg-gradient-to-br from-blue-600/10 to-purple-600/10 border border-blue-500/20">
            <h3 className="font-medium text-white mb-2">Yield Optimization</h3>
            <p className="text-sm text-slate-400">
              Automatically allocate funds across protocols for maximum yield while managing risk.
            </p>
          </div>
          <div className="p-4 rounded-lg bg-gradient-to-br from-green-600/10 to-emerald-600/10 border border-green-500/20">
            <h3 className="font-medium text-white mb-2">Cross-Protocol Strategies</h3>
            <p className="text-sm text-slate-400">
              Combine lending, staking, and liquidity provision for enhanced returns.
            </p>
          </div>
          <div className="p-4 rounded-lg bg-gradient-to-br from-yellow-600/10 to-orange-600/10 border border-yellow-500/20">
            <h3 className="font-medium text-white mb-2">Risk Management</h3>
            <p className="text-sm text-slate-400">
              Advanced risk assessment and automatic position adjustments.
            </p>
          </div>
          <div className="p-4 rounded-lg bg-gradient-to-br from-purple-600/10 to-pink-600/10 border border-purple-500/20">
            <h3 className="font-medium text-white mb-2">Real-time Monitoring</h3>
            <p className="text-sm text-slate-400">
              24/7 monitoring of positions with instant alerts and rebalancing.
            </p>
          </div>
        </div>
      </div>

      {/* Transaction Modal */}
      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title={`${modalAction === 'deposit' ? 'Deposit' : 'Withdraw'} Funds`}
        size="sm"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-white mb-1">Amount</label>
            <input
              type="number"
              step="0.01"
              min="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="Enter amount"
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-white mb-1">Asset</label>
            <select
              value={asset}
              onChange={(e) => setAsset(e.target.value)}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
            >
              <option>USDC</option>
              <option>USDT</option>
              <option>ETH</option>
              <option>KES</option>
            </select>
          </div>

          {modalAction === 'deposit' && (
            <div>
              <label className="block text-sm font-medium text-white mb-1">Payment Method</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              >
                <option value="crypto">Crypto</option>
                <option value="mpesa">M-Pesa</option>
                <option value="bank">Bank Transfer</option>
              </select>
              <p className="text-xs text-slate-400 mt-1">
                {paymentMethod === 'mpesa' ? 'Note: M-Pesa only supports KES' : ''}
                {paymentMethod === 'bank' ? 'Note: Bank transfers may take 1-2 business days' : ''}
              </p>
            </div>
          )}

          {modalAction === 'withdraw' && (
            <div>
              <label className="block text-sm font-medium text-white mb-1">Wallet Address</label>
              <input
                type="text"
                value={walletAddress}
                onChange={(e) => setWalletAddress(e.target.value)}
                placeholder="0x..."
                className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 font-mono text-sm"
              />
              <p className="text-xs text-slate-400 mt-1">Enter a valid Ethereum address (0x...)</p>
            </div>
          )}

          <div className="flex gap-2 pt-4">
            <Button
              onClick={() => setShowModal(false)}
              variant="outline"
              className="flex-1"
              disabled={modalLoading}
            >
              Cancel
            </Button>
            <Button
              onClick={executeTransaction}
              className="flex-1 bg-blue-600 hover:bg-blue-700"
              disabled={modalLoading}
            >
              {modalLoading ? 'Processing...' : `Confirm ${modalAction === 'deposit' ? 'Deposit' : 'Withdrawal'}`}
            </Button>
          </div>
        </div>
      </Modal>
    </section>
  );
}