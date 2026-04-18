import { ReactNode, createContext, useContext, useState, useCallback } from 'react';
import { CheckCircle, XCircle, AlertCircle, Info, X } from 'lucide-react';

export type NotificationType = 'success' | 'error' | 'warning' | 'info';

interface NotificationAction {
  label: string;
  url: string;
  target?: string;
}

interface Notification {
  id: string;
  type: NotificationType;
  title: string;
  message?: string;
  duration?: number;
  action?: NotificationAction;
}


interface NotificationContextType {
  notifications: Notification[];
  addNotification: (notification: Omit<Notification, 'id'>) => void;
  removeNotification: (id: string) => void;
  clearAll: () => void;
}

const NotificationContext = createContext<NotificationContextType | undefined>(undefined);

export function useNotifications() {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error('useNotifications must be used within a NotificationProvider');
  }
  return context;
}

interface NotificationProviderProps {
  children: ReactNode;
}

export function NotificationProvider({ children }: NotificationProviderProps) {
  const [notifications, setNotifications] = useState<Notification[]>([]);

  const addNotification = useCallback((notification: Omit<Notification, 'id'>) => {
    const id = Date.now().toString();
    const newNotification = { ...notification, id };

    setNotifications(prev => [...prev, newNotification]);

    // Auto remove after duration
    if (notification.duration !== 0) {
      setTimeout(() => {
        removeNotification(id);
      }, notification.duration || 5000);
    }
  }, []);

  const removeNotification = useCallback((id: string) => {
    setNotifications(prev => prev.filter(n => n.id !== id));
  }, []);

  const clearAll = useCallback(() => {
    setNotifications([]);
  }, []);

  return (
    <NotificationContext.Provider value={{
      notifications,
      addNotification,
      removeNotification,
      clearAll
    }}>
      {children}
      <NotificationContainer />
    </NotificationContext.Provider>
  );
}

function NotificationContainer() {
  const { notifications, removeNotification } = useNotifications();

  if (notifications.length === 0) return null;

  return (
    <div className="fixed top-4 right-4 z-[80] space-y-2 max-w-sm">
      {notifications.map(notification => (
        <NotificationToast
          key={notification.id}
          notification={notification}
          onClose={() => removeNotification(notification.id)}
        />
      ))}
    </div>
  );
}

interface NotificationToastProps {
  notification: Notification;
  onClose: () => void;
}

function NotificationToast({ notification, onClose }: NotificationToastProps) {
  const { type, title, message, action } = notification;

  const typeStyles = {
    success: {
      bg: 'bg-green-500/10 border-green-500/20',
      icon: <CheckCircle className="w-5 h-5 text-green-400" />,
      text: 'text-green-400'
    },
    error: {
      bg: 'bg-red-500/10 border-red-500/20',
      icon: <XCircle className="w-5 h-5 text-red-400" />,
      text: 'text-red-400'
    },
    warning: {
      bg: 'bg-yellow-500/10 border-yellow-500/20',
      icon: <AlertCircle className="w-5 h-5 text-yellow-400" />,
      text: 'text-yellow-400'
    },
    info: {
      bg: 'bg-blue-500/10 border-blue-500/20',
      icon: <Info className="w-5 h-5 text-blue-400" />,
      text: 'text-blue-400'
    }
  };

  const style = typeStyles[type];
  const messageLines = message?.split('\n') || [];

  return (
    <div className={`
      p-4 rounded-lg border backdrop-blur-sm shadow-lg
      animate-in slide-in-from-right-2 fade-in-0 duration-300
      ${style.bg}
    `}>
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0 mt-0.5">
          {style.icon}
        </div>
        <div className="flex-1 min-w-0">
          <p className={`text-sm font-medium ${style.text}`}>
            {title}
          </p>
          {messageLines.length > 0 && (
            <div className="text-sm text-slate-300 mt-2 space-y-1.5">
              {messageLines.map((line, idx) => (
                <div key={idx} className={line.trim().startsWith('Transaction ID:') || line.trim().startsWith('Next:') ? 'text-slate-400 text-xs' : ''}>
                  {line}
                </div>
              ))}
            </div>
          )}
          {action && (
            <a
              href={action.url}
              target={action.target || '_blank'}
              rel="noopener noreferrer"
              className="inline-block mt-3 px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium rounded transition-colors"
            >
              {action.label}
            </a>
          )}
        </div>
        <button
          onClick={onClose}
          className="flex-shrink-0 p-1 hover:bg-white/10 rounded transition-colors"
        >
          <X className="w-4 h-4 text-slate-400 hover:text-white" />
        </button>
      </div>
    </div>
  );
}

// Quick notification helpers
export function useNotificationHelpers() {
  const { addNotification } = useNotifications();

  const success = useCallback((title: string, message?: string) => {
    addNotification({ type: 'success', title, message });
  }, [addNotification]);

  const error = useCallback((title: string, message?: string, action?: { label: string; url: string }) => {
    addNotification({ type: 'error', title, message, action });
  }, [addNotification]);

  const warning = useCallback((title: string, message?: string) => {
    addNotification({ type: 'warning', title, message });
  }, [addNotification]);

  const info = useCallback((title: string, message?: string) => {
    addNotification({ type: 'info', title, message });
  }, [addNotification]);

  return {
    success,
    error,
    warning,
    info,
  };
}