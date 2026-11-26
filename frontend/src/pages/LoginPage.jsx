import React, { useState } from 'react';
import {
  Landmark,
  ShieldCheck,
  Lock,
  Mail,
  Eye,
  EyeOff,
  UserCheck,
  Building,
  CheckCircle2,
  AlertCircle,
  KeyRound,
  ArrowRight
} from 'lucide-react';
import { loginUser } from '../services/api';

export default function LoginPage({ onLoginSuccess, currentTab, setActiveTab }) {
  const [email, setEmail] = useState('collector@nagpur.gov.in');
  const [password, setPassword] = useState('NagpurAdmin@2026!');
  const [showPassword, setShowPassword] = useState(false);
  const [role, setRole] = useState('Administrator');
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState(null);

  const demoAccounts = [
    {
      name: 'Dr. Vipin Deshmukh (Collector & DM)',
      role: 'Administrator',
      email: 'collector@nagpur.gov.in',
      password: 'NagpurAdmin@2026!',
      badge: 'Collectorate Admin',
    },
    {
      name: 'S. K. Raut (District Planning Officer)',
      role: 'Officer',
      email: 'planning.officer@nagpur.gov.in',
      password: 'GovtOfficer@2026!',
      badge: 'Zilla Parishad Officer',
    },
    {
      name: 'District System Administrator',
      role: 'Administrator',
      email: 'admin@nagpur.gov.in',
      password: 'NagpurAdmin@2026!',
      badge: 'District IT Admin',
    },
  ];

  const handleSelectAccount = (acc) => {
    setEmail(acc.email);
    setPassword(acc.password);
    setRole(acc.role);
    setError(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please provide valid official credentials.');
      return;
    }
    setLoading(true);
    setError(null);

    try {
      const res = await loginUser({
        username_or_email: email,
        password: password,
        role: role,
      });

      const { access_token, user, permissions } = res.data;
      localStorage.setItem('nagpur_token', access_token);
      localStorage.setItem('nagpur_user', JSON.stringify(user));
      localStorage.setItem('nagpur_permissions', JSON.stringify(permissions));

      setSuccess(true);
      if (onLoginSuccess) {
        onLoginSuccess(user);
      }
      setTimeout(() => {
        if (setActiveTab) setActiveTab('dashboard');
      }, 700);
    } catch (err) {
      const detail = err.response?.data?.detail || 'Authentication failed. Please verify credentials.';
      setError(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center py-6 px-4">
      <div className="max-w-xl w-full bg-white border border-slate-200 rounded-2xl shadow-xl p-6 sm:p-8">
        {/* Header */}
        <div className="text-center space-y-2 mb-6">
          <div className="mx-auto w-14 h-14 rounded-2xl bg-gradient-to-tr from-blue-700 via-indigo-600 to-emerald-600 flex items-center justify-center shadow-lg shadow-blue-500/20 mb-3">
            <Landmark className="w-8 h-8 text-white" />
          </div>
          <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
            Nagpur Rural AI Village Simulator
          </h2>
          <p className="text-xs text-slate-500">
            Government of Maharashtra • Zilla Parishad & Collectorate Planning Division
          </p>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-50 border border-blue-200 text-blue-700 text-[11px] font-medium mt-1">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Authorized Official Role-Based Access Control</span>
          </div>
        </div>

        {/* Demo Quick Logins */}
        <div className="mb-6">
          <label className="block text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
            Select Official Role Profile (Pre-Populates Credentials):
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {demoAccounts.map((acc) => {
              const isSelected = email === acc.email;
              return (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => handleSelectAccount(acc)}
                  className={`text-left p-2.5 rounded-xl border text-xs transition-all ${
                    isSelected
                      ? 'border-blue-500 bg-blue-50 text-slate-900 shadow-sm ring-1 ring-blue-500/30'
                      : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-300 hover:bg-slate-100'
                  }`}
                >
                  <div className="font-semibold text-slate-900 truncate">{acc.name}</div>
                  <div className="text-[10px] text-slate-500 truncate mt-0.5 font-mono">{acc.role}</div>
                  <span className={`inline-block mt-1 text-[9px] px-1.5 py-0.5 rounded font-mono font-semibold ${
                    acc.role === 'Administrator' ? 'bg-amber-50 text-amber-700 border border-amber-200' : 'bg-blue-50 text-blue-700 border border-blue-200'
                  }`}>
                    {acc.badge}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {success && (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>Identity authenticated with JWT Bearer session. Redirecting to Executive Dashboard...</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Official Email Address or Username
            </label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="text"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="collector@nagpur.gov.in"
                className="w-full pl-10 pr-4 py-2.5 bg-white border border-slate-200 rounded-xl text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Official Secret Password
            </label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full pl-10 pr-10 py-2.5 bg-white border border-slate-200 rounded-xl text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm"
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 text-xs"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Designated Government Role
            </label>
            <div className="relative">
              <KeyRound className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 bg-white border border-slate-200 rounded-xl text-xs text-slate-800 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 shadow-sm"
              >
                <option value="Administrator">Administrator (District Collector / System Admin)</option>
                <option value="Officer">Government Officer (Planning Officer / BDO)</option>
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-4 py-2.5 px-4 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold flex items-center justify-center gap-2 shadow-sm transition-all"
          >
            {loading ? (
              <span className="flex items-center gap-2">
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Verifying Credentials & Generating Token...
              </span>
            ) : (
              <span className="flex items-center gap-1.5">
                <span>Authenticate & Access Dashboard</span>
                <ArrowRight className="w-4 h-4" />
              </span>
            )}
          </button>
        </form>

        <div className="mt-6 pt-4 border-t border-slate-100 text-center">
          <p className="text-[10px] text-slate-400">
            Protected by Government of Maharashtra Cyber Security Policy • All actions logged with timestamp and IP address.
          </p>
        </div>
      </div>
    </div>
  );
}
