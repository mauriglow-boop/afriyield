export interface MarketAsset {
  id: string;
  symbol: string;
  name: string;
  price: number;
  price_change_24h: number;
  volume_24h: number;
  market_cap: number;
  apy: number;
  available: number;
}

export interface PortfolioPosition {
  asset: string;
  balance: number;
  value: number;
  protocol: string;
}

export interface StrategyCard {
  id: string;
  name: string;
  description: string;
  apy: number;
  risk_level: string;
  allocation: { staking: number; lending: number; lp: number };
  protocols: string[];
}

export interface TransactionRow {
  id: string;
  type: string;
  amount: number;
  asset: string;
  status: string;
  timestamp: string;
  tx_hash?: string;
}
