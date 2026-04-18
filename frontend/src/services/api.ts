/* Copyright 2026 GEMTEC_ICTs info@gemtecicts.org */
import axios, { AxiosResponse } from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('afriToken');
  if (token && config.headers) {
    config.headers.Authorization = `Token ${token}`;
    console.log(`[API] Setting Authorization header with token: ${token.substring(0, 10)}...`);
  } else if (!token) {
    console.warn('[API] No token found in localStorage for Authentication');
  }
  console.log(`[API] ${config.method?.toUpperCase()} ${config.url} with headers:`, config.headers);
  return config;
});

// Add response error interceptor for better logging
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      // Server responded with error status
      console.error(`[API Error] Status ${error.response.status}:`, {
        url: error.config?.url,
        method: error.config?.method,
        status: error.response.status,
        data: error.response.data,
      });
    } else if (error.request) {
      // Request made but no response
      console.error('[API Error] No Response:', {
        url: error.config?.url,
        message: error.message,
      });
    } else {
      console.error('[API Error] Unknown Error:', error.message);
    }
    return Promise.reject(error);
  }
);

export const apiService = {
  health: (): Promise<AxiosResponse> => api.get('/health/'),
  getPortfolio: (): Promise<AxiosResponse> => api.get('/portfolio/'),
  getStrategies: (): Promise<AxiosResponse> => api.get('/strategies/'),
  getTransactions: (): Promise<AxiosResponse> => api.get('/transactions/'),
  getAnalytics: (timeframe = '30d'): Promise<AxiosResponse> => api.get(`/analytics/?timeframe=${timeframe}`),
  getBridge: (): Promise<AxiosResponse> => api.get('/bridge/'),
  login: (credentials: { email?: string; username?: string; password: string }): Promise<AxiosResponse> => api.post('/auth/login/', credentials),
  register: (credentials: { email: string; username: string; password: string; ethereum_address: string; phone_number?: string }): Promise<AxiosResponse> => api.post('/auth/register/', credentials),
  walletLogin: (data: { ethereum_address: string; signature: string; message: string }): Promise<AxiosResponse> => api.post('/auth/wallet-login/', data),
  getProfile: (): Promise<AxiosResponse> => api.get('/profile/'),
  updateProfile: (data: any): Promise<AxiosResponse> => api.patch('/profile/', data),
  deposit: (data: any): Promise<AxiosResponse> => api.post('/deposit/', data),
  withdraw: (data: any): Promise<AxiosResponse> => api.post('/withdraw/', data),
  initiateBridge: (data: any): Promise<AxiosResponse> => api.post('/bridge/', data),
  getWallet: (chainId?: number): Promise<AxiosResponse> => api.get(`/wallet/${chainId ? `?chain_id=${chainId}` : ''}`),
  transferTokens: (data: any): Promise<AxiosResponse> => api.post('/wallet/transfer/', data),
  swap: (data: any): Promise<AxiosResponse> => api.post('/wallet/swap/', data),
  estimateGas: (data: any): Promise<AxiosResponse> => api.post('/wallet/gas-estimate/', data),
  interactWithContract: (data: any): Promise<AxiosResponse> => api.post('/wallet/contract/', data),
  getNFTs: (): Promise<AxiosResponse> => api.get('/wallet/nfts/'),
  getDeFiProtocols: (): Promise<AxiosResponse> => api.get('/defi/protocols/'),
  interactWithDeFi: (data: any): Promise<AxiosResponse> => api.post('/defi/interact/', data),
  getProtocolMetrics: (): Promise<AxiosResponse> => api.get('/analytics/protocols/'),
  getUserAnalytics: (): Promise<AxiosResponse> => api.get('/analytics/user/'),
  getRiskAnalytics: (): Promise<AxiosResponse> => api.get('/analytics/risk/'),
  
  // AI Engine Endpoints
  getAIMarketAnalysis: (): Promise<AxiosResponse> => api.get('/ai/market-analysis/'),
  getAIRecommendation: (): Promise<AxiosResponse> => api.get('/ai/recommendation/'),
  getAIRiskAssessment: (): Promise<AxiosResponse> => api.get('/ai/risk-assessment/'),
  checkAIAutoRebalance: (): Promise<AxiosResponse> => api.get('/ai/auto-rebalance/'),
  executeAIAutoRebalance: (): Promise<AxiosResponse> => api.post('/ai/auto-rebalance/', {}),
  getAIEngineStatus: (): Promise<AxiosResponse> => api.get('/ai/status/'),
};
