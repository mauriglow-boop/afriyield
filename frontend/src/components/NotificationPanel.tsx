import { useState } from 'react';
import { X, ChevronDown, CheckCircle, AlertCircle, XCircle } from 'lucide-react';

export interface TransactionNotification {
  id: string;
  type: 'deposit' | 'withdraw' | 'transfer' | 'swap';
  status: 'pending' | 'completed' | 'failed';
  title: string;
  description: string;
  amount?: string;
  asset?: string;
  timestamp: Date;
  transactionId?: string;
}

interface NotificationPanelProps {
  isOpen: boolean;
  onClose: () => void;
  transactions: TransactionNotification[];
}

export function NotificationPanel({ isOpen, onClose, transactions }: NotificationPanelProps) {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  if (!isOpen) return null;

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-5 h-5 text-green-400" />;
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-400" />;
      default:
        return <AlertCircle className="w-5 h-5 text-yellow-400" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-500/10 border-green-500/20';
      case 'failed':
        return 'bg-red-500/10 border-red-500/20';
      default:
        return 'bg-yellow-500/10 border-yellow-500/20';
    }
  };

  const formatTime = (date: Date) => {
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (minutes < 1) return 'just now';
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    if (days < 7) return `${days}d ago`;
    return date.toLocaleDateString();
  };

  return (
    <div className="fixed inset-0 z-40 flex items-start justify-end pt-20">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/30 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Panel */}
      <div className="relative w-full max-w-md max-h-[calc(100vh-120px)] bg-slate-900 border border-slate-800 rounded-lg shadow-2xl overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-slate-800">
          <div>
            <h2 className="text-lg font-semibold text-white">Notifications</h2>
            <p className="text-sm text-slate-400 mt-1">
              {transactions.length} recent transaction{transactions.length !== 1 ? 's' : ''}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-slate-800 rounded-lg transition-colors"
          >
            <X className="w-5 h-5 text-slate-400" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto">
          {transactions.length === 0 ? (
            <div className="p-6 text-center">
              <div className="text-slate-400 text-sm">
                No transactions yet. Start by making your first deposit.
              </div>
            </div>
          ) : (
            <div className="p-4 space-y-2">
              {transactions.map((tx) => (
                <div
                  key={tx.id}
                  className={`border rounded-lg transition-colors ${getStatusColor(tx.status)}`}
                >
                  {/* Main Row */}
                  <button
                    onClick={() =>
                      setExpandedId(expandedId === tx.id ? null : tx.id)
                    }
                    className="w-full p-4 flex items-center gap-3 hover:bg-white/5 transition-colors"
                  >
                    <div className="flex-shrink-0">{getStatusIcon(tx.status)}</div>
                    <div className="flex-1 min-w-0 text-left">
                      <p className="text-sm font-medium text-slate-100 truncate">
                        {tx.title}
                      </p>
                      <p className="text-xs text-slate-400 mt-1">
                        {formatTime(tx.timestamp)}
                      </p>
                    </div>
                    {tx.amount && (
                      <div className="text-right flex-shrink-0">
                        <p className="text-sm font-medium text-slate-100">
                          {tx.amount} {tx.asset}
                        </p>
                      </div>
                    )}
                    {transactions.length > 1 && (
                      <ChevronDown
                        className={`w-4 h-4 text-slate-400 transition-transform ${
                          expandedId === tx.id ? 'rotate-180' : ''
                        }`}
                      />
                    )}
                  </button>

                  {/* Expanded Content */}
                  {expandedId === tx.id && (
                    <div className="border-t border-white/10 px-4 py-3 bg-white/5">
                      <div className="space-y-2 text-sm">
                        <div>
                          <p className="text-slate-400">Status</p>
                          <p className="text-slate-100 capitalize">{tx.status}</p>
                        </div>
                        <div>
                          <p className="text-slate-400">Description</p>
                          <p className="text-slate-100">{tx.description}</p>
                        </div>
                        {tx.transactionId && (
                          <div>
                            <p className="text-slate-400">Transaction ID</p>
                            <p className="text-slate-100 font-mono text-xs break-all">
                              {tx.transactionId}
                            </p>
                          </div>
                        )}
                        <div>
                          <p className="text-slate-400">Time</p>
                          <p className="text-slate-100">
                            {tx.timestamp.toLocaleString()}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        {transactions.length > 0 && (
          <div className="border-t border-slate-800 p-4 bg-slate-800/50">
            <button className="w-full px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium transition-colors">
              View All Transactions
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
