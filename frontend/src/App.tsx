import { Route, Routes, Navigate, useLocation, Outlet } from 'react-router-dom';
import { useWallet } from './contexts/WalletContext';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { NotificationProvider } from './components/Notifications';
import { WalletProvider } from './contexts/WalletContext';
import { Landing } from './pages/Landing';
import { Dashboard } from './pages/Dashboard';
import { Markets } from './pages/Markets';
import { Portfolio } from './pages/Portfolio';
import { Strategies } from './pages/Strategies';
import { Wallet } from './pages/Wallet';
import { DeFi } from './pages/DeFi';
import { AIDashboard } from './pages/AIDashboard';
import { Terms } from './pages/Terms';
import { Login } from './pages/Login';
import { Profile } from './pages/Profile';

function AppLayout() {
  const { isConnected } = useWallet();
  const location = useLocation();
  const token = typeof window !== 'undefined' ? localStorage.getItem('afriToken') : null;

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  if (!isConnected && location.pathname !== '/app/wallet') {
    return <Navigate to="/app/wallet" replace />;
  }

  return (
    <div className="min-h-screen w-screen overflow-x-hidden bg-afri bg-afri-gradient text-slate-100">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,_rgba(251,191,36,0.16),_transparent_25%),radial-gradient(circle_at_bottom_right,_rgba(16,185,129,0.12),_transparent_25%)] pointer-events-none"></div>
      <div className="relative flex min-h-screen">
        <Sidebar />

        <main className="flex-1 p-4 sm:p-6 lg:p-8 overflow-x-hidden">
          <Header />
          <div className="space-y-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}

function App() {
  return (
    <WalletProvider>
      <NotificationProvider>
        <Routes>
          {/* Landing page - no sidebar/header */}
          <Route path="/" element={<Landing />} />

          {/* Authenticated pages - with sidebar/header */}
          <Route path="/app/*" element={<AppLayout />}>
            <Route path="" element={<Navigate to="/app/wallet" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="ai-dashboard" element={<AIDashboard />} />
            <Route path="markets" element={<Markets />} />
            <Route path="portfolio" element={<Portfolio />} />
            <Route path="strategies" element={<Strategies />} />
            <Route path="wallet" element={<Wallet />} />
            <Route path="defi" element={<DeFi />} />
            <Route path="profile" element={<Profile />} />
          </Route>

          {/* Login page - separate layout */}
          <Route path="/login" element={<Login />} />
          <Route path="/terms" element={<Terms />} />

          {/* Redirect old routes to new structure */}
          <Route path="/dashboard" element={<Navigate to="/app/dashboard" replace />} />
          <Route path="/markets" element={<Navigate to="/app/markets" replace />} />
          <Route path="/portfolio" element={<Navigate to="/app/portfolio" replace />} />
          <Route path="/strategies" element={<Navigate to="/app/strategies" replace />} />
          <Route path="/wallet" element={<Navigate to="/app/wallet" replace />} />
          <Route path="/defi" element={<Navigate to="/app/defi" replace />} />

          {/* Catch all */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </NotificationProvider>
    </WalletProvider>
  );
}

export default App;
