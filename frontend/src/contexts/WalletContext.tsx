import { createContext, useContext, useState, useRef, useEffect, ReactNode } from 'react';
import { ethers } from 'ethers';
import { apiService } from '../services/api';

export interface WalletState {
  address: string | null;
  chainId: number | null;
  isConnected: boolean;
  isAuthenticated: boolean;
  isConnecting: boolean;
  provider: ethers.BrowserProvider | null;
  signer: ethers.JsonRpcSigner | null;
}

interface WalletContextType extends WalletState {
  connect: (walletType: 'metamask' | 'walletconnect' | 'binance') => Promise<void>;
  disconnect: () => void;
  switchNetwork: (chainId: number) => Promise<void>;
  signMessage: (message: string) => Promise<string>;
  authenticateWallet: () => Promise<void>;
}

const WalletContext = createContext<WalletContextType | undefined>(undefined);

export function useWallet() {
  const context = useContext(WalletContext);
  if (!context) {
    throw new Error('useWallet must be used within a WalletProvider');
  }
  return context;
}

interface WalletProviderProps {
  children: ReactNode;
}

export function WalletProvider({ children }: WalletProviderProps) {
  const [walletState, setWalletState] = useState<WalletState>({
    address: null,
    chainId: null,
    isConnected: false,
    isAuthenticated: false,
    isConnecting: false,
    provider: null,
    signer: null,
  });
  const idleTimerRef = useRef<number | null>(null);
  const authAttemptedRef = useRef<boolean>(false);
  const AUTO_LOGOUT_MS = 5 * 60 * 1000; // 5 minutes

  const clearIdleTimer = () => {
    if (idleTimerRef.current !== null) {
      window.clearTimeout(idleTimerRef.current);
      idleTimerRef.current = null;
    }
  };

  const clearSessionExpiry = () => {
    localStorage.removeItem('afriExpiry');
  };

  const handleAutoLogout = () => {
    console.info('Session expired due to inactivity. Logging out.');
    localStorage.removeItem('afriToken');
    localStorage.removeItem('afriUser');
    clearSessionExpiry();
    disconnect();
  };

  const setSessionExpiry = (expiresAt?: number) => {
    const expiry = expiresAt ?? Date.now() + AUTO_LOGOUT_MS;
    localStorage.setItem('afriExpiry', expiry.toString());
    return expiry;
  };

  const resetIdleTimer = () => {
    clearIdleTimer();
    setSessionExpiry();
    idleTimerRef.current = window.setTimeout(handleAutoLogout, AUTO_LOGOUT_MS);
  };

  const initializeIdleTimer = () => {
    const token = localStorage.getItem('afriToken');
    if (!token) return;

    const expiry = Number(localStorage.getItem('afriExpiry'));
    const now = Date.now();

    if (expiry && expiry > now) {
      clearIdleTimer();
      idleTimerRef.current = window.setTimeout(handleAutoLogout, expiry - now);
    } else {
      handleAutoLogout();
    }
  };

  // Check if wallet is already connected on mount
  useEffect(() => {
    checkExistingConnection();
    const cleanup = setupEventListeners();
    initializeIdleTimer();

    return () => {
      clearIdleTimer();
      if (cleanup) cleanup();
    };
  }, []);

  useEffect(() => {
    const restoreAuthentication = async () => {
      const token = localStorage.getItem('afriToken');
      if (!token && walletState.address && walletState.signer && !authAttemptedRef.current) {
        authAttemptedRef.current = true;
        try {
          await authenticateWallet();
        } catch (err: any) {
          // Check if this is a user rejection (normal behavior)
          const isUserRejection = err?.code === 'ACTION_REJECTED' ||
                                 err?.code === 4001 ||
                                 err?.message?.includes('user rejected') ||
                                 err?.message?.includes('User rejected');

          if (isUserRejection) {
            console.log('User rejected wallet signature - disconnecting wallet');
          } else {
            console.warn('Unable to restore wallet authentication:', err);
          }
          disconnect();
        }
      }
    };

    restoreAuthentication();
  }, [walletState.address, walletState.signer]);

  const setupEventListeners = () => {
    if (typeof window === 'undefined') return;

    const ethereum = window.ethereum;
    const binance = window.BinanceChain;

    const attachListeners = (provider: any) => {
      if (!provider || !provider.on) return;
      provider.on('accountsChanged', handleAccountsChanged);
      provider.on('chainChanged', handleChainChanged);
      provider.on('disconnect', handleDisconnect);
    };

    attachListeners(ethereum);
    attachListeners(binance);

    const activityEvents = ['mousemove', 'mousedown', 'keydown', 'scroll', 'touchstart'];
    const handleUserActivity = () => {
      if (localStorage.getItem('afriToken')) {
        resetIdleTimer();
      }
    };

    activityEvents.forEach(event => window.addEventListener(event, handleUserActivity));

    return () => {
      activityEvents.forEach(event => window.removeEventListener(event, handleUserActivity));
    };
  };

  const checkExistingConnection = async () => {
    if (typeof window === 'undefined' || !window.ethereum) return;

    try {
      const provider = new ethers.BrowserProvider(window.ethereum);
      const accounts = await provider.listAccounts();

      if (accounts.length > 0) {
        const network = await provider.getNetwork();
        const signer = await provider.getSigner();

        setWalletState({
          address: accounts[0].address,
          chainId: Number(network.chainId),
          isConnected: true,
          isAuthenticated: false,
          isConnecting: false,
          provider,
          signer,
        });
      }
    } catch (error) {
      console.error('Error checking existing connection:', error);
    }
  };

  const handleAccountsChanged = (accounts: string[]) => {
    if (accounts.length === 0) {
      disconnect();
    } else {
      setWalletState(prev => ({
        ...prev,
        address: accounts[0],
      }));
    }
  };

  const handleChainChanged = (chainId: string) => {
    setWalletState(prev => ({
      ...prev,
      chainId: Number(chainId),
    }));
    // Reload the page to avoid any state inconsistencies
    window.location.reload();
  };

  const handleDisconnect = () => {
    disconnect();
  };

  const getInjectedProvider = () => {
    if (typeof window === 'undefined') return null;

    const ethereum = (window.ethereum as any) || null;
    if (ethereum) {
      if (Array.isArray(ethereum.providers)) {
        return ethereum.providers.find((p: any) => p.isMetaMask || p.isBinanceChain) || ethereum.providers[0];
      }
      return ethereum;
    }

    const web3Provider = (window as any).web3?.currentProvider || null;
    return web3Provider;
  };

  const getBinanceProvider = () => {
    if (typeof window === 'undefined') return null;

    if (window.BinanceChain) {
      return window.BinanceChain;
    }

    const ethereum = (window.ethereum as any) || null;
    if (!ethereum) return null;

    if (ethereum.isBinanceChain) {
      return ethereum;
    }

    if (Array.isArray(ethereum.providers)) {
      const binanceInArray = ethereum.providers.find((p: any) => p.isBinanceChain);
      if (binanceInArray) return binanceInArray;
    }

    return ethereum;
  };

  const connect = async (walletType: 'metamask' | 'walletconnect' | 'binance') => {
    if (typeof window === 'undefined') return;

    setWalletState(prev => ({ ...prev, isConnecting: true }));

    try {
      let provider: ethers.BrowserProvider;
      let rawProvider: any;

      if (walletType === 'metamask') {
        rawProvider = getInjectedProvider();
        if (!rawProvider) {
          throw new Error('No injected wallet provider detected. Please install MetaMask or another browser wallet.');
        }

        provider = new ethers.BrowserProvider(rawProvider);
        await rawProvider.request({ method: 'eth_requestAccounts' });
      } else if (walletType === 'binance') {
        rawProvider = getBinanceProvider();

        if (!rawProvider) {
          throw new Error('Binance Chain Wallet not installed. Please install the Binance Chain Wallet extension.');
        }

        provider = new ethers.BrowserProvider(rawProvider);
        await rawProvider.request({ method: 'eth_requestAccounts' });
      } else {
        throw new Error('WalletConnect not implemented yet');
      }

      const network = await provider.getNetwork();
      const signer = await provider.getSigner();
      const address = await signer.getAddress();

      if (walletType === 'binance' && Number(network.chainId) !== 56) {
        try {
          await switchNetwork(56);
        } catch (switchError) {
          console.warn('Unable to switch Binance Chain network automatically:', switchError);
        }
      }

      setWalletState({
        address,
        chainId: Number(network.chainId),
        isConnected: true,
        isAuthenticated: false,
        isConnecting: false,
        provider,
        signer,
      });

      try {
        const loginMessage = `Sign in to AfriYield with address ${address}`;
        const signature = await signer.signMessage(loginMessage);
        const response = await apiService.walletLogin({
          ethereum_address: address,
          signature,
          message: loginMessage,
        });

        if (!response.data?.token) {
          throw new Error(response.data?.error || 'Wallet authentication failed');
        }

        localStorage.setItem('afriToken', response.data.token);
        if (response.data.user) {
          localStorage.setItem('afriUser', JSON.stringify(response.data.user));
        }
        setWalletState(prev => ({ ...prev, isAuthenticated: true }));
        resetIdleTimer();
      } catch (authError: any) {
        // Check if this is a user rejection (normal behavior)
        console.log('Auth error:', authError);
        const isUserRejection = authError?.code === 'ACTION_REJECTED' ||
                               authError?.code === 4001 ||
                               authError?.message?.includes('user rejected') ||
                               authError?.message?.includes('User rejected');

        if (isUserRejection) {
          console.log('User rejected wallet signature - wallet connected but not authenticated');
          setWalletState(prev => ({ ...prev, isConnected: true, isAuthenticated: false, isConnecting: false }));
          localStorage.removeItem('afriToken');
          localStorage.removeItem('afriUser');
          clearSessionExpiry();
          throw new Error('Wallet signature rejected. Please sign the message to authenticate.');
        } else {
          console.warn('Wallet login failed:', authError);
          setWalletState(prev => ({ ...prev, isConnected: false, isAuthenticated: false, isConnecting: false }));
          localStorage.removeItem('afriToken');
          localStorage.removeItem('afriUser');
          clearSessionExpiry();
          throw authError;
        }
      }

    } catch (error: any) {
      console.error('Error connecting wallet:', error);
      setWalletState(prev => ({ ...prev, isConnecting: false }));
      throw error;
    }
  };

  const disconnect = () => {
    localStorage.removeItem('afriToken');
    localStorage.removeItem('afriUser');
    clearSessionExpiry();
    clearIdleTimer();
    authAttemptedRef.current = false; // Reset auth attempt flag
    setWalletState(prev => ({ ...prev, isAuthenticated: false }));

    setWalletState({
      address: null,
      chainId: null,
      isConnected: false,
      isAuthenticated: false,
      isConnecting: false,
      provider: null,
      signer: null,
    });
  };

  const switchNetwork = async (chainId: number) => {
    if (!walletState.provider) return;

    const rawProvider = (window.ethereum || window.BinanceChain || (walletState.provider as any).provider) as any;
    if (!rawProvider || !rawProvider.request) {
      throw new Error('No wallet provider available for network switching');
    }

    try {
      await rawProvider.request({
        method: 'wallet_switchEthereumChain',
        params: [{ chainId: `0x${chainId.toString(16)}` }],
      });
    } catch (error: any) {
      // If the chain doesn't exist, add it
      if (error.code === 4902) {
        await addNetwork(chainId);
      } else {
        throw error;
      }
    }
  };

  const addNetwork = async (chainId: number) => {
    if (!window.ethereum) return;

    const networkParams = getNetworkParams(chainId);

    await window.ethereum.request({
      method: 'wallet_addEthereumChain',
      params: [networkParams],
    });
  };

  const getNetworkParams = (chainId: number) => {
    const networks: Record<number, any> = {
      1: {
        chainId: '0x1',
        chainName: 'Ethereum Mainnet',
        nativeCurrency: { name: 'Ether', symbol: 'ETH', decimals: 18 },
        rpcUrls: ['https://mainnet.infura.io/v3/'],
        blockExplorerUrls: ['https://etherscan.io/'],
      },
      137: {
        chainId: '0x89',
        chainName: 'Polygon Mainnet',
        nativeCurrency: { name: 'MATIC', symbol: 'MATIC', decimals: 18 },
        rpcUrls: ['https://polygon-rpc.com/'],
        blockExplorerUrls: ['https://polygonscan.com/'],
      },
      80001: {
        chainId: '0x13881',
        chainName: 'Polygon Mumbai',
        nativeCurrency: { name: 'MATIC', symbol: 'MATIC', decimals: 18 },
        rpcUrls: ['https://rpc-mumbai.maticvigil.com/'],
        blockExplorerUrls: ['https://mumbai.polygonscan.com/'],
      },
      56: {
        chainId: '0x38',
        chainName: 'Binance Smart Chain',
        nativeCurrency: { name: 'Binance Coin', symbol: 'BNB', decimals: 18 },
        rpcUrls: ['https://bsc-dataseed.binance.org/'],
        blockExplorerUrls: ['https://bscscan.com/'],
      },
    };

    return networks[chainId] || networks[1];
  };

  const signMessage = async (message: string): Promise<string> => {
    if (!walletState.signer) {
      throw new Error('Wallet not connected');
    }

    return await walletState.signer.signMessage(message);
  };

  const authenticateWallet = async (): Promise<void> => {
    if (!walletState.address || !walletState.signer) {
      throw new Error('Wallet not connected');
    }

    const loginMessage = `Sign in to AfriYield with address ${walletState.address}`;
    const signature = await walletState.signer.signMessage(loginMessage);
    const response = await apiService.walletLogin({
      ethereum_address: walletState.address,
      signature,
      message: loginMessage,
    });

    if (!response.data?.token) {
      throw new Error(response.data?.error || 'Wallet authentication failed');
    }

    localStorage.setItem('afriToken', response.data.token);
    if (response.data.user) {
      localStorage.setItem('afriUser', JSON.stringify(response.data.user));
    }
    setWalletState(prev => ({ ...prev, isAuthenticated: true }));
    resetIdleTimer();
  };

  const contextValue: WalletContextType = {
    ...walletState,
    connect,
    disconnect,
    switchNetwork,
    signMessage,
    authenticateWallet,
  };

  return (
    <WalletContext.Provider value={contextValue}>
      {children}
    </WalletContext.Provider>
  );
}

// Extend window.ethereum type
declare global {
  interface Window {
    ethereum?: any;
    BinanceChain?: any;
  }
}