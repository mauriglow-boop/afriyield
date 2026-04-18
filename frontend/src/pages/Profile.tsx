import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useNotificationHelpers } from '../components/Notifications';
import { Button } from '../components/Forms';
import { User, Phone, MapPin, Shield, Bell, Settings } from 'lucide-react';

interface UserProfile {
  id: number;
  user: {
    id: number;
    username: string;
    email: string;
  };
  phone_number: string;
  country: string;
  kyc_verified: boolean;
  kyc_level: number;
  ethereum_address: string;
  preferred_asset: string;
  risk_preference: string;
  email_notifications: boolean;
  sms_notifications: boolean;
  two_factor_enabled: boolean;
}

export function Profile() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formData, setFormData] = useState({
    phone_number: '',
    country: 'KE',
    preferred_asset: 'ETH',
    risk_preference: 'balanced',
    email_notifications: true,
    sms_notifications: false,
  });

  const navigate = useNavigate();
  const { success, error: notifyError } = useNotificationHelpers();

  useEffect(() => {
    loadProfile();
  }, []);

  const loadProfile = async () => {
    try {
      const response = await apiService.getProfile();
      setProfile(response.data);
      setFormData({
        phone_number: response.data.phone_number || '',
        country: response.data.country || 'KE',
        preferred_asset: response.data.preferred_asset || 'ETH',
        risk_preference: response.data.risk_preference || 'balanced',
        email_notifications: response.data.email_notifications ?? true,
        sms_notifications: response.data.sms_notifications ?? false,
      });
    } catch (err: any) {
      const errorMsg = err.response?.data?.error || 'Failed to load profile';
      notifyError('Profile Error', errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);

    try {
      const response = await apiService.updateProfile(formData);
      setProfile(response.data);
      success('Profile Updated', 'Your profile has been updated successfully');
    } catch (err: any) {
      const errorMsg = err.response?.data?.error || 'Failed to update profile';
      notifyError('Update Failed', errorMsg);
    } finally {
      setSaving(false);
    }
  };

  const handleInputChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald mx-auto mb-4"></div>
          <p className="text-slate-400">Loading profile...</p>
        </div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-400">Profile not found</p>
        <Button onClick={() => navigate('/app/wallet')} className="mt-4">
          Go to Wallet
        </Button>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="section-card p-6">
        <div className="flex items-center gap-4">
          <div className="p-3 bg-emerald/20 rounded-full">
            <User className="w-8 h-8 text-emerald" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">{profile.user.username}</h1>
            <p className="text-slate-400">{profile.user.email}</p>
          </div>
        </div>
      </div>

      {/* Profile Form */}
      <form onSubmit={handleSubmit} className="section-card p-6 space-y-6">
        <div className="flex items-center gap-3 mb-6">
          <Settings className="w-6 h-6 text-slate-400" />
          <h2 className="text-xl font-semibold text-white">Profile Settings</h2>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {/* Phone Number - Critical for M-Pesa */}
          <div>
            <label className="block text-sm font-medium text-white mb-2">
              <Phone className="w-4 h-4 inline mr-2" />
              Phone Number *
            </label>
            <input
              type="tel"
              value={formData.phone_number}
              onChange={(e) => handleInputChange('phone_number', e.target.value)}
              placeholder="+254712345678"
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-emerald"
              required
            />
            <p className="text-xs text-slate-400 mt-1">
              Required for M-Pesa deposits. Format: +254XXXXXXXXX
            </p>
          </div>

          {/* Country */}
          <div>
            <label className="block text-sm font-medium text-white mb-2">
              <MapPin className="w-4 h-4 inline mr-2" />
              Country
            </label>
            <select
              value={formData.country}
              onChange={(e) => handleInputChange('country', e.target.value)}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-emerald"
            >
              <option value="KE">Kenya</option>
              <option value="UG">Uganda</option>
              <option value="TZ">Tanzania</option>
              <option value="RW">Rwanda</option>
              <option value="ET">Ethiopia</option>
              <option value="NG">Nigeria</option>
              <option value="ZA">South Africa</option>
            </select>
          </div>

          {/* Preferred Asset */}
          <div>
            <label className="block text-sm font-medium text-white mb-2">
              Preferred Asset
            </label>
            <select
              value={formData.preferred_asset}
              onChange={(e) => handleInputChange('preferred_asset', e.target.value)}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-emerald"
            >
              <option value="ETH">Ethereum (ETH)</option>
              <option value="USDC">USD Coin (USDC)</option>
              <option value="USDT">Tether (USDT)</option>
            </select>
          </div>

          {/* Risk Preference */}
          <div>
            <label className="block text-sm font-medium text-white mb-2">
              Risk Preference
            </label>
            <select
              value={formData.risk_preference}
              onChange={(e) => handleInputChange('risk_preference', e.target.value)}
              className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white focus:outline-none focus:border-emerald"
            >
              <option value="conservative">Conservative</option>
              <option value="balanced">Balanced</option>
              <option value="aggressive">Aggressive</option>
            </select>
          </div>
        </div>

        {/* Notification Preferences */}
        <div className="space-y-4">
          <h3 className="text-lg font-medium text-white flex items-center gap-2">
            <Bell className="w-5 h-5" />
            Notification Preferences
          </h3>

          <div className="space-y-3">
            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                checked={formData.email_notifications}
                onChange={(e) => handleInputChange('email_notifications', e.target.checked)}
                className="rounded border-slate-600 text-emerald focus:ring-emerald"
              />
              <span className="text-slate-300">Email notifications</span>
            </label>

            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                checked={formData.sms_notifications}
                onChange={(e) => handleInputChange('sms_notifications', e.target.checked)}
                className="rounded border-slate-600 text-emerald focus:ring-emerald"
              />
              <span className="text-slate-300">SMS notifications (requires phone number)</span>
            </label>
          </div>
        </div>

        {/* KYC Status */}
        <div className="p-4 bg-slate-800/50 rounded-lg">
          <div className="flex items-center gap-3 mb-2">
            <Shield className="w-5 h-5 text-slate-400" />
            <h3 className="text-lg font-medium text-white">KYC Status</h3>
          </div>
          <div className="flex items-center gap-4">
            <span className={`px-3 py-1 rounded-full text-sm font-medium ${
              profile.kyc_verified
                ? 'bg-green-500/20 text-green-400'
                : 'bg-yellow-500/20 text-yellow-400'
            }`}>
              {profile.kyc_verified ? 'Verified' : 'Pending Verification'}
            </span>
            <span className="text-slate-400 text-sm">
              Level {profile.kyc_level}
            </span>
          </div>
        </div>

        {/* Submit Button */}
        <div className="flex justify-end pt-4">
          <Button
            type="submit"
            disabled={saving}
            className="bg-emerald hover:bg-emerald/90"
          >
            {saving ? 'Saving...' : 'Save Changes'}
          </Button>
        </div>
      </form>
    </div>
  );
}