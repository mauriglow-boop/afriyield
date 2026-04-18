import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useWallet } from '../contexts/WalletContext';
import { apiService } from '../services/api';
import { LoadingCard, ErrorCard } from '../components/Loading';
import { WalletConnect } from '../components/WalletConnect';
import { Button } from '../components/Forms';
import { useNotificationHelpers } from '../components/Notifications';
import { NotificationPanel, type TransactionNotification } from '../components/NotificationPanel';
import { Modal } from '../components/Modal';
import { Send, Download, Upload, RefreshCw, ExternalLink, Copy, Check, LogOut, PlusCircle, Bell } from 'lucide-react';

interface WalletData {
  wallet_address: string;
  network: string;
  chain_id: number;
  balances: Array<{
    symbol: string;
    name: string;
    balance: number;
    usd_value: number;
    contract_address: string | null;
  }>;
  total_usd_value: number;
}

export function Wallet() {
  const { address, chainId, isConnected, isAuthenticated, connect, disconnect } = useWallet();
  const [walletData, setWalletData] = useState<WalletData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);
  const { success, error: showError } = useNotificationHelpers();

  // Modal state
  const [showModal, setShowModal] = useState(false);
  const [modalAction, setModalAction] = useState<'deposit' | 'withdraw' | 'transfer' | 'swap' | null>(null);
  const [modalLoading, setModalLoading] = useState(false);

  // Form state
  const [amount, setAmount] = useState('');
  const [asset, setAsset] = useState('ETH');
  const [recipientAddress, setRecipientAddress] = useState('');
  const [swapFrom, setSwapFrom] = useState('ETH');
  const [swapTo, setSwapTo] = useState('USDC');
  const [showNotificationPanel, setShowNotificationPanel] = useState(false);
  const [transactionNotifications, setTransactionNotifications] = useState<TransactionNotification[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    if (isConnected && isAuthenticated) {
      loadWalletData();
    }
  }, [isConnected, isAuthenticated, chainId]);

  const loadWalletData = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await apiService.getWallet(chainId ?? undefined);
      setWalletData(response.data);
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.response?.data?.error || err.message || 'Failed to load wallet data';
      setError(errorMsg);
      showError('Wallet Error', errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const detectPreferredWalletType = (): 'metamask' | 'binance' => {
    if (typeof window === 'undefined') return 'metamask';
    if ((window.ethereum as any)?.isMetaMask) return 'metamask';
    if (window.BinanceChain || (window.ethereum as any)?.isBinanceChain) return 'binance';
    return 'metamask';
  };

  const handleConnect = async () => {
    try {
      const walletType = detectPreferredWalletType();
      await connect(walletType);
    } catch (err: any) {
      showError('Connection Failed', err.message);
    }
  };

  const handleConnectNewWallet = async () => {
    disconnect();
    await handleConnect();
  };

  const handleLogout = () => {
    disconnect();
    localStorage.removeItem('afriToken');
    localStorage.removeItem('afriUser');
    navigate('/login');
  };

  const copyAddress = async () => {
    if (address) {
      await navigator.clipboard.writeText(address);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
      success('Address copied to clipboard');
    }
  };

  const formatAddress = (addr: string) => {
    return `${addr.slice(0, 6)}...${addr.slice(-4)}`;
  };

  const getChainName = (chainId: number) => {
    const chains: Record<number, string> = {
      1: 'Ethereum Mainnet',
      137: 'Polygon',
      80001: 'Mumbai Testnet',
      56: 'BSC',
      43114: 'Avalanche',
    };
    return chains[chainId] || `Chain ${chainId}`;
  };

  // Wallet action handlers
  const handleWalletAction = (action: 'deposit' | 'withdraw' | 'transfer' | 'swap') => {
    setModalAction(action);
    setShowModal(true);
  };

  // Add transaction to notification panel
  const addTransactionNotification = (
    type: 'deposit' | 'withdraw' | 'transfer' | 'swap',
    status: 'pending' | 'completed' | 'failed',
    title: string,
    description: string,
    transactionId?: string,
    amount?: string,
    asset?: string
  ) => {
    const notification: TransactionNotification = {
      id: transactionId || Date.now().toString(),
      type,
      status,
      title,
      description,
      transactionId,
      amount,
      asset,
      timestamp: new Date(),
    };
    setTransactionNotifications(prev => [notification, ...prev]);
  };

  const executeWalletAction = async () => {
    if (!amount || parseFloat(amount) <= 0) {
      showError('Invalid Amount', 'Please enter a valid amount');
      return;
    }

    // Validate action-specific fields
    if (modalAction === 'withdraw') {
      if (!address) {
        showError('Wallet Not Connected', 'Please connect your wallet to withdraw funds');
        return;
      }
      // Validate Ethereum address format (0x + 40 hex characters)
      if (!/^0x[a-fA-F0-9]{40}$/.test(address)) {
        showError('Invalid Address', 'Wallet address is not a valid Ethereum address');
        return;
      }
    }

    if (modalAction === 'transfer') {
      if (!recipientAddress) {
        showError('Invalid Address', 'Please enter a recipient address');
        return;
      }
      // Validate Ethereum address format
      if (!/^0x[a-fA-F0-9]{40}$/.test(recipientAddress)) {
        showError('Invalid Address', 'Recipient address is not a valid Ethereum address');
        return;
      }
    }

    setModalLoading(true);
    try {
      switch (modalAction) {
        case 'deposit':
          const depositData = {
            amount: amount,
            asset,
            payment_method: 'crypto',
          };
          console.log('[Wallet] Sending deposit request:', depositData);
          const depositResponse = await apiService.deposit(depositData);
          const depositTxId = depositResponse.data.transaction_id;
          addTransactionNotification(
            'deposit',
            'pending',
            '✓ Deposit Initiated',
            `Deposit of ${amount} ${asset} has been initiated`,
            depositTxId,
            amount,
            asset
          );
          success(
            '✓ Deposit Initiated',
            `Your deposit of ${amount} ${asset} has been initiated. Transaction ID: ${depositTxId}\n\nNext: Monitor your wallet for the incoming transaction. It typically takes 2-5 minutes to confirm.`
          );
          break;

        case 'withdraw':
          if (!address) {
            showError('Wallet Not Connected', 'Please connect your wallet to withdraw funds');
            return;
          }
          const withdrawData = {
            amount: amount,
            asset,
            wallet_address: address,
          };
          console.log('[Wallet] Sending withdraw request:', withdrawData);
          const withdrawResponse = await apiService.withdraw(withdrawData);
          const withdrawTxId = withdrawResponse.data.transaction_id;
          const withdrawAddressDisplay = address.substring(0, 6) + '...' + address.substring(38);
          addTransactionNotification(
            'withdraw',
            'pending',
            '✓ Withdrawal Initiated',
            `Withdrawal of ${amount} ${asset} to ${withdrawAddressDisplay}`,
            withdrawTxId,
            amount,
            asset
          );
          success(
            '✓ Withdrawal Initiated',
            `Your withdrawal of ${amount} ${asset} to ${withdrawAddressDisplay} has been initiated. Transaction ID: ${withdrawTxId}\n\nNext: Your funds should arrive in your wallet within 5-15 minutes. Check your transaction history for updates.`
          );
          break;

        case 'transfer':
          if (!recipientAddress) {
            showError('Invalid Address', 'Please enter a recipient address');
            return;
          }
          const transferData = {
            amount: amount,
            asset,
            to_address: recipientAddress,
          };
          console.log('[Wallet] Sending transfer request:', transferData);
          const transferResponse = await apiService.transferTokens(transferData);
          const transferTxId = transferResponse.data.transaction_id;
          const recipientAddressDisplay = recipientAddress.substring(0, 6) + '...' + recipientAddress.substring(38);
          addTransactionNotification(
            'transfer',
            'pending',
            '✓ Transfer Initiated',
            `Transfer of ${amount} ${asset} to ${recipientAddressDisplay}`,
            transferTxId,
            amount,
            asset
          );
          success(
            '✓ Transfer Initiated',
            `Your transfer of ${amount} ${asset} to ${recipientAddressDisplay} has been initiated. Transaction ID: ${transferTxId}\n\nNext: The recipient should receive the funds within 2-5 minutes. You can track the transaction using the provided ID.`
          );
          break;

        case 'swap':
          const swapData = {
            amount: amount,
            from_asset: swapFrom,
            to_asset: swapTo,
          };
          console.log('[Wallet] Sending swap request:', swapData);
          const swapResponse = await apiService.swap(swapData);
          const swapTxId = swapResponse.data.transaction_id;
          addTransactionNotification(
            'swap',
            'pending',
            '✓ Swap Initiated',
            `Swap of ${amount} ${swapFrom} to ${swapTo}`,
            swapTxId,
            amount,
            swapFrom
          );
          success(
            '✓ Swap Initiated',
            `Your swap of ${amount} ${swapFrom} to ${swapTo} has been initiated. Transaction ID: ${swapTxId}\n\nNext: Your new tokens will appear in your wallet within 3-10 minutes. Check your portfolio balance for the updated amounts.`
          );
          break;

        default:
          showError('Error', 'Unknown action');
          return;
      }

      // Reset form and close modal
      setAmount('');
      setAsset('ETH');
      setRecipientAddress('');
      setShowModal(false);
      setModalAction(null);

    } catch (err: any) {
      console.error('Wallet action failed:', err);
      
      // Parse detailed error information
      const errorData = err.response?.data;
      let errorTitle = 'Transaction Failed';
      let errorMessage = 'An unexpected error occurred. Please try again.';
      
      console.log('Error data:', errorData);
      console.log('Error response status:', err.response?.status);
      
      // Handle insufficient balance errors
      if (errorData?.error && typeof errorData.error === 'string' && errorData.error.toLowerCase().includes('insufficient balance')) {
        const match = errorData.error.match(/Available:\s*([\d.eE+-]+)/);
        const availableBalance = match ? match[1] : 'unknown';
        errorTitle = '⚠️ Insufficient Balance';
        errorMessage = `You don't have enough ${asset} to complete this transaction.\n\nAvailable balance: ${availableBalance} ${asset}\nRequested amount: ${amount} ${asset}\n\nNext: Deposit more funds to your account or reduce the transaction amount.`;
        console.log('[ERROR] Insufficient balance detected:', { availableBalance, amount, asset });
      }
      // Handle invalid address errors
      else if (errorData?.error && typeof errorData.error === 'string' && errorData.error.toLowerCase().includes('invalid')) {
        errorTitle = '❌ Invalid Address';
        errorMessage = `The wallet address format is invalid.\n\nExpected format: 0x followed by 40 hexadecimal characters\n\nNext: Double-check the address and try again.`;
        console.log('[ERROR] Invalid address detected:', errorData.error);
      }
      // Handle validation errors (field-specific)
      else if (typeof errorData === 'object' && !errorData.error) {
        errorTitle = '❌ Validation Error';
        const errors = Object.entries(errorData)
          .map(([field, msg]: any) => `${field}: ${Array.isArray(msg) ? msg[0] : msg}`)
          .join('\n');
        errorMessage = `Please check the following:\n\n${errors}\n\nNext: Verify your inputs and try again.`;
        console.log('[ERROR] Validation errors:', errorData);
      }
      // Handle generic API errors
      else if (errorData?.error) {
        errorTitle = '❌ Transaction Error';
        errorMessage = `${errorData.error}\n\nNext: Please try again or contact support if the issue persists.`;
        console.log('[ERROR] API error:', errorData.error);
      }
      // Handle network errors
      else if (err.message === 'Network Error') {
        errorTitle = '❌ Connection Error';
        errorMessage = `Unable to connect to the server.\n\nNext: Check your internet connection and try again.`;
        console.log('[ERROR] Network error');
      }
      
      showError(errorTitle, errorMessage);
      
      // Full error log for debugging
      console.error('Full error response:', err.response?.data);
    } finally {
      setModalLoading(false);
    }
  };

  if (!isConnected) {
    return (
      <section className="space-y-6">
        <div className="section-card p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Wallet</p>
              <h1 className="mt-3 text-3xl font-semibold text-white">Secure wallet access</h1>
              <p className="mt-2 text-slate-300">
                Connect your wallet to access DeFi features, manage tokens, and interact with protocols.
              </p>
            </div>
            <div>
              <WalletConnect autoOpen={!isConnected} />
              <Button onClick={handleConnect} className="mt-4 w-full bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700">
                Connect Wallet
              </Button>
            </div>
          </div>
        </div>

        <div className="section-card p-6">
          <h2 className="text-xl font-semibold text-white mb-6">Why connect your wallet?</h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            <div className="p-4 rounded-lg bg-slate-800/50">
              <div className="w-10 h-10 bg-green-500/20 rounded-lg flex items-center justify-center mb-3">
                <Send className="w-5 h-5 text-green-400" />
              </div>
              <h3 className="font-medium text-white mb-2">Token Transfers</h3>
              <p className="text-sm text-slate-400">Send and receive tokens securely across networks</p>
            </div>
            <div className="p-4 rounded-lg bg-slate-800/50">
              <div className="w-10 h-10 bg-blue-500/20 rounded-lg flex items-center justify-center mb-3">
                <Upload className="w-5 h-5 text-blue-400" />
              </div>
              <h3 className="font-medium text-white mb-2">DeFi Interactions</h3>
              <p className="text-sm text-slate-400">Access lending, staking, and yield farming protocols</p>
            </div>
            <div className="p-4 rounded-lg bg-slate-800/50">
              <div className="w-10 h-10 bg-purple-500/20 rounded-lg flex items-center justify-center mb-3">
                <Download className="w-5 h-5 text-purple-400" />
              </div>
              <h3 className="font-medium text-white mb-2">NFT Management</h3>
              <p className="text-sm text-slate-400">View and manage your NFT collection</p>
            </div>
          </div>
        </div>
      </section>
    );
  }

  if (loading) {
    return (
      <section className="space-y-6">
        <LoadingCard />
        <div className="grid gap-6 md:grid-cols-2">
          <LoadingCard className="h-48" />
          <LoadingCard className="h-48" />
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="space-y-6">
        <ErrorCard
          title="Wallet Error"
          message={error}
          onRetry={loadWalletData}
        />
        <div className="section-card p-6 bg-slate-800/50 border border-slate-700">
          <h3 className="font-semibold text-white mb-3">Troubleshooting tips:</h3>
          <ul className="space-y-2 text-sm text-slate-300">
            <li>• Make sure your wallet address is properly configured</li>
            <li>• Check that you're connected to the correct network (Chain ID: {chainId})</li>
            <li>• Try refreshing the page or reconnecting your wallet</li>
            <li>• If the problem persists, try connecting a different wallet</li>
          </ul>
          <Button onClick={handleConnectNewWallet} className="mt-4 w-full bg-blue-600 hover:bg-blue-700">
            Connect Different Wallet
          </Button>
        </div>
      </section>
    );
  }

  const isBscNetwork = chainId === 56;

  return (
    <section className="space-y-6">
      <div className="section-card p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.24em] text-slate-400">Wallet</p>
            <h1 className="mt-3 text-3xl font-semibold text-white">Secure wallet access</h1>
            <p className="mt-2 text-slate-300">
              Manage your tokens, view balances, and interact with DeFi protocols.
            </p>
          </div>
          <Button onClick={loadWalletData} variant="outline" className="flex items-center gap-2">
            <RefreshCw className="w-4 h-4" />
            Refresh
          </Button>
        </div>
        {isBscNetwork && (
          <div className="mt-4 rounded-lg border border-yellow-500/30 bg-yellow-500/10 p-4 text-yellow-100">
            <p className="font-semibold">Binance Smart Chain (BSC) connected</p>
            <p className="text-sm text-yellow-200">
              You are on BSC. Some workflow and token balances may differ from Ethereum mainnet.
            </p>
          </div>
        )}
      </div>

      <div className="section-card p-6 border border-white/10 bg-slate-950/80">
        <div className="flex flex-col gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.28em] text-slate-400">Wallet Settings</p>
            <h2 className="mt-2 text-2xl font-semibold text-white">Manage connected wallet</h2>
            <p className="mt-2 text-slate-300 max-w-2xl">
              Use these controls to disconnect or connect a new wallet without leaving the platform.
            </p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-3 w-full">
            <Button onClick={handleConnectNewWallet} className="w-full sm:w-auto bg-emerald-500/95 hover:bg-emerald-400/95 flex items-center justify-center gap-2">
              <PlusCircle className="w-4 h-4" />
              Connect New Wallet
            </Button>
            <Button onClick={handleLogout} className="w-full sm:w-auto bg-red-500/90 hover:bg-red-500/80 flex items-center justify-center gap-2">
              <LogOut className="w-4 h-4" />
              Logout
            </Button>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="section-card p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Account Information</h2>
          <div className="space-y-4">
            <div>
              <p className="text-sm text-slate-400">Connected Address</p>
              <div className="flex items-center gap-2 mt-1">
                <p className="text-white font-mono">{formatAddress(address!)}</p>
                <button
                  onClick={copyAddress}
                  className="p-1 hover:bg-slate-700 rounded transition-colors"
                >
                  {copied ? <Check className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4 text-slate-400" />}
                </button>
                <a
                  href={`https://etherscan.io/address/${address}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="p-1 hover:bg-slate-700 rounded transition-colors"
                >
                  <ExternalLink className="w-4 h-4 text-slate-400" />
                </a>
              </div>
            </div>
            <div>
              <p className="text-sm text-slate-400">Network</p>
              <p className="text-white">{getChainName(chainId!)}</p>
            </div>
            <div>
              <p className="text-sm text-slate-400">Total Balance</p>
              <p className="text-2xl font-bold text-white">
                ${walletData?.total_usd_value.toLocaleString() || '0.00'}
              </p>
            </div>
          </div>
        </div>

        <div className="section-card p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Token Balances</h2>
          <div className="space-y-3">
            {walletData?.balances.map((token) => (
              <div key={token.symbol} className="flex items-center justify-between p-3 rounded-lg bg-slate-800/50">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-500 rounded-full flex items-center justify-center">
                    <span className="text-white font-bold text-xs">{token.symbol.slice(0, 2)}</span>
                  </div>
                  <div>
                    <p className="text-white font-medium">{token.name}</p>
                    <p className="text-slate-400 text-sm">{token.symbol}</p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-white font-medium">{token.balance.toFixed(4)}</p>
                  <p className="text-slate-400 text-sm">${token.usd_value.toFixed(2)}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="section-card p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-semibold text-white">Wallet Actions</h2>
          <button
            onClick={() => setShowNotificationPanel(true)}
            className="relative p-2 rounded-lg bg-slate-800 hover:bg-slate-700 transition-colors"
          >
            <Bell className="w-5 h-5 text-slate-300" />
            {transactionNotifications.length > 0 && (
              <span className="absolute top-1 right-1 w-2 h-2 bg-blue-500 rounded-full"></span>
            )}
          </button>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <button
            onClick={() => handleWalletAction('deposit')}
            className="p-4 rounded-lg bg-gradient-to-br from-green-600 to-green-700 hover:from-green-700 hover:to-green-800 transition-all flex flex-col items-center gap-2"
          >
            <Download className="w-6 h-6" />
            <span className="font-medium">Deposit</span>
          </button>
          <button
            onClick={() => handleWalletAction('withdraw')}
            className="p-4 rounded-lg bg-gradient-to-br from-red-600 to-red-700 hover:from-red-700 hover:to-red-800 transition-all flex flex-col items-center gap-2"
          >
            <Upload className="w-6 h-6" />
            <span className="font-medium">Withdraw</span>
          </button>
          <button
            onClick={() => handleWalletAction('transfer')}
            className="p-4 rounded-lg bg-gradient-to-br from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 transition-all flex flex-col items-center gap-2"
          >
            <Send className="w-6 h-6" />
            <span className="font-medium">Transfer</span>
          </button>
          <button
            onClick={() => handleWalletAction('swap')}
            className="p-4 rounded-lg bg-gradient-to-br from-purple-600 to-purple-700 hover:from-purple-700 hover:to-purple-800 transition-all flex flex-col items-center gap-2"
          >
            <RefreshCw className="w-6 h-6" />
            <span className="font-medium">Swap</span>
          </button>
        </div>
      </div>

      {/* Wallet Action Modal */}
      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title={`${modalAction?.charAt(0).toUpperCase()}${modalAction?.slice(1)} ${modalAction === 'transfer' ? 'Tokens' : modalAction === 'swap' ? 'Tokens' : 'Funds'}`}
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
              <option value="ETH">ETH</option>
              <option value="USDC">USDC</option>
              <option value="USDT">USDT</option>
              <option value="KES">KES</option>
            </select>
          </div>

          {modalAction === 'transfer' && (
            <div>
              <label className="block text-sm font-medium text-white mb-1">Recipient Address</label>
              <input
                type="text"
                value={recipientAddress}
                onChange={(e) => setRecipientAddress(e.target.value)}
                placeholder="0x..."
                className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 font-mono text-sm"
              />
              <p className="text-xs text-slate-400 mt-1">Enter a valid Ethereum address (0x...)</p>
            </div>
          )}

          {modalAction === 'swap' && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-white mb-1">From</label>
                <select
                  value={swapFrom}
                  onChange={(e) => setSwapFrom(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
                >
                  <option value="ETH">ETH</option>
                  <option value="USDC">USDC</option>
                  <option value="USDT">USDT</option>
                </select>
              </div>
              <div className="flex items-center justify-center">
                <RefreshCw className="w-5 h-5 text-slate-400" />
              </div>
              <div>
                <label className="block text-sm font-medium text-white mb-1">To</label>
                <select
                  value={swapTo}
                  onChange={(e) => setSwapTo(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
                >
                  <option value="USDC">USDC</option>
                  <option value="USDT">USDT</option>
                  <option value="ETH">ETH</option>
                </select>
              </div>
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
              onClick={executeWalletAction}
              className="flex-1 bg-blue-600 hover:bg-blue-700"
              disabled={modalLoading || (modalAction === 'transfer' && !recipientAddress) || !amount}
            >
              {modalLoading ? 'Processing...' : `Confirm ${modalAction?.charAt(0).toUpperCase()}${modalAction?.slice(1)}`}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Notification Panel */}
      <NotificationPanel
        isOpen={showNotificationPanel}
        onClose={() => setShowNotificationPanel(false)}
        transactions={transactionNotifications}
      />
    </section>
  );
}
