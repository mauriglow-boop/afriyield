import { useState, useEffect } from 'react';
import { Wallet, ChevronDown, ExternalLink, Copy, Check } from 'lucide-react';
import { useWallet } from '../contexts/WalletContext';
import { Modal } from '../components/Modal';
import { Button } from '../components/Forms';
import { useNotificationHelpers } from '../components/Notifications';

interface WalletConnectProps {
  autoOpen?: boolean;
  hideTrigger?: boolean;
}

export function WalletConnect({ autoOpen = false, hideTrigger = false }: WalletConnectProps) {
  const { address, chainId, isConnected, isConnecting, connect, disconnect } = useWallet();
  const [showModal, setShowModal] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const [copied, setCopied] = useState(false);
  const { success, error: notifyError } = useNotificationHelpers();

  useEffect(() => {
    if (autoOpen && !isConnected) {
      setShowModal(true);
    }
  }, [autoOpen, isConnected]);

  const handleConnect = async (walletType: 'metamask' | 'walletconnect' | 'binance') => {
    try {
      await connect(walletType);
      setShowModal(false);
      success('Wallet connected successfully!');
    } catch (err: any) {
      const errorMessage = err.message;
      let installAction: { label: string; url: string } | undefined;

      if (errorMessage.includes('MetaMask') || errorMessage.includes('injected')) {
        installAction = {
          label: 'Install MetaMask',
          url: 'https://metamask.io/download/'
        };
      } else if (errorMessage.includes('Binance')) {
        installAction = {
          label: 'Install Binance Wallet',
          url: 'https://www.bnbchain.org/en/wallets'
        };
      }

      notifyError('Connection failed', errorMessage, installAction);
    }
  };

  const handleDisconnect = () => {
    disconnect();
    setShowDropdown(false);
    success('Wallet disconnected');
  };

  const copyAddress = async () => {
    if (address) {
      await navigator.clipboard.writeText(address);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const formatAddress = (addr: string) => {
    return `${addr.slice(0, 6)}...${addr.slice(-4)}`;
  };

  const getChainName = (chainId: number) => {
    const chains: Record<number, string> = {
      1: 'Ethereum',
      137: 'Polygon',
      80001: 'Mumbai',
      56: 'BSC',
      43114: 'Avalanche',
    };
    return chains[chainId] || `Chain ${chainId}`;
  };

  const getExplorerUrl = (address: string) => {
    if (chainId === 56) {
      return `https://bscscan.com/address/${address}`;
    }
    return `https://etherscan.io/address/${address}`;
  };

  if (!isConnected) {
    return (
      <>
        {!hideTrigger && (
          <Button
            onClick={() => setShowModal(true)}
            disabled={isConnecting}
            className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white border-0"
          >
            {isConnecting ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />
                Connecting...
              </>
            ) : (
              <>
                <Wallet className="w-4 h-4 mr-2" />
                Connect Wallet
              </>
            )}
          </Button>
        )}

        <Modal
          isOpen={showModal}
          onClose={() => setShowModal(false)}
          title="Connect Your Wallet"
          size="sm"
        >
          <div className="space-y-4">
            <p className="text-slate-300 text-center">
              Connect your wallet to access AfriYield DeFi features
            </p>

            <div className="space-y-3">
              <button
                onClick={() => handleConnect('metamask')}
                className="w-full p-4 bg-slate-800 hover:bg-slate-700 rounded-lg transition-colors flex items-center gap-3"
              >
                <div className="w-8 h-8 bg-orange-500 rounded-full flex items-center justify-center">
                  <span className="text-white font-bold text-sm">M</span>
                </div>
                <div className="text-left">
                  <div className="font-medium text-white">MetaMask</div>
                  <div className="text-sm text-slate-400">Connect using browser extension</div>
                </div>
              </button>

                <button
                onClick={() => handleConnect('binance')}
                className="w-full p-4 bg-slate-800 hover:bg-slate-700 rounded-lg transition-colors flex items-center gap-3"
              >
                <div className="w-8 h-8 bg-yellow-500 rounded-full flex items-center justify-center">
                  <span className="text-slate-950 font-bold text-sm">B</span>
                </div>
                <div className="text-left">
                  <div className="font-medium text-white">Binance Chain Wallet</div>
                  <div className="text-sm text-slate-400">Connect to BSC via Binance wallet</div>
                </div>
              </button>
              <div className="rounded-lg border border-yellow-500/30 bg-yellow-500/10 p-3 text-yellow-100">
                <p className="text-sm">
                  Binance Chain Wallet works best on the Binance Smart Chain network. If your wallet is on another chain, please switch to BSC for best results.
                </p>
              </div>

              <button
                onClick={() => handleConnect('walletconnect')}
                className="w-full p-4 bg-slate-800 hover:bg-slate-700 rounded-lg transition-colors flex items-center gap-3 opacity-50 cursor-not-allowed"
              >
                <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                  <span className="text-white font-bold text-sm">W</span>
                </div>
                <div className="text-left">
                  <div className="font-medium text-white">WalletConnect</div>
                  <div className="text-sm text-slate-400">Scan with mobile wallet</div>
                </div>
                <div className="text-xs text-slate-500 ml-auto">Coming Soon</div>
              </button>
            </div>

            <div className="text-xs text-slate-500 text-center">
              By connecting your wallet, you agree to our{' '}
              <a href="/terms" className="text-blue-400 hover:text-blue-300 underline">
                Terms of Service
              </a>.
            </div>
          </div>
        </Modal>
      </>
    );
  }

  return (
    <div className="relative">
      <button
        onClick={() => setShowDropdown(!showDropdown)}
        className="flex items-center gap-2 bg-slate-800 hover:bg-slate-700 px-4 py-2 rounded-lg transition-colors"
      >
        <div className="w-2 h-2 bg-green-400 rounded-full"></div>
        <span className="text-white font-medium">
          {formatAddress(address!)}
        </span>
        <ChevronDown className="w-4 h-4 text-slate-400" />
      </button>

      {showDropdown && (
        <div className="absolute top-full right-0 mt-2 w-64 bg-slate-800 border border-slate-700 rounded-lg shadow-xl z-[200]">
          <div className="p-4 border-b border-slate-700">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-slate-400">Connected Wallet</span>
              <div className="flex items-center gap-1">
                <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                <span className="text-xs text-green-400">Connected</span>
              </div>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-white font-mono text-sm">{formatAddress(address!)}</span>
              <button
                onClick={copyAddress}
                className="p-1 hover:bg-slate-700 rounded transition-colors"
              >
                {copied ? (
                  <Check className="w-4 h-4 text-green-400" />
                ) : (
                  <Copy className="w-4 h-4 text-slate-400" />
                )}
              </button>
            </div>
          </div>

          <div className="p-4 border-b border-slate-700">
            <div className="flex items-center justify-between gap-3">
              <span className="text-sm text-slate-400">Network</span>
              <div className="flex items-center gap-2">
                <span className="text-white text-sm">{getChainName(chainId!)}</span>
                {chainId === 56 && (
                  <span className="inline-flex rounded-full bg-yellow-500/20 px-2 py-0.5 text-[11px] text-yellow-200 uppercase tracking-[0.16em]">
                    BSC
                  </span>
                )}
              </div>
            </div>
          </div>

          <div className="p-4 space-y-2">
            <button
              onClick={() => window.open(getExplorerUrl(address!), '_blank')}
              className="w-full flex items-center gap-2 p-2 hover:bg-slate-700 rounded transition-colors text-left"
            >
              <ExternalLink className="w-4 h-4 text-slate-400" />
              <span className="text-white text-sm">View on Explorer</span>
            </button>

            <button
              onClick={handleDisconnect}
              className="w-full flex items-center gap-2 p-2 hover:bg-red-600/20 rounded transition-colors text-left"
            >
              <Wallet className="w-4 h-4 text-red-400" />
              <span className="text-red-400 text-sm">Disconnect Wallet</span>
            </button>
          </div>
        </div>
      )}

      {/* Click outside to close dropdown */}
      {showDropdown && (
        <div
          className="fixed inset-0 z-[190]"
          onClick={() => setShowDropdown(false)}
        />
      )}
    </div>
  );
}