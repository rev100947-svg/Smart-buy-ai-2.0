import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../services/api';
import { Language, SUPPORTED_LANGUAGES } from '../utils/i18n';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [showReset, setShowReset] = useState(false);
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [resetMsg, setResetMsg] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Login failed');
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-slate-900">Welcome back</h1>
        <p className="mt-1 text-sm text-slate-500">Sign in to access your alerts, watchlist, and AI recommendations.</p>

        {error && <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">{error}</div>}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
            />
          </div>
          <button type="submit" className="w-full rounded-xl bg-blue-600 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">
            Sign In
          </button>
        </form>

        <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4 text-xs">
          <button
            type="button"
            onClick={() => {
              setEmail('demo@smartbuy.ai');
              setPassword('Demo@1234');
            }}
            className="rounded-lg border border-slate-300 px-2.5 py-1 text-slate-700 hover:border-blue-600"
          >
            Fill Demo User
          </button>
          <button
            type="button"
            onClick={() => {
              setEmail('admin@smartbuy.ai');
              setPassword('Admin@1234');
            }}
            className="rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1 text-amber-800 hover:border-amber-500"
          >
            Fill Demo Admin
          </button>
        </div>

        <p className="mt-4 text-center text-xs text-slate-500">
          Don't have an account? <Link to="/signup" className="font-semibold text-blue-600 hover:underline">Sign up</Link>
          {' • '}
          <button type="button" onClick={() => setShowReset((v) => !v)} className="font-semibold text-blue-600 hover:underline">
            Forgot password?
          </button>
        </p>

        {showReset && (
          <div className="mt-4 space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
            <div className="font-bold text-slate-900">Reset Password</div>
            <div className="flex gap-2">
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Account email"
                className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-slate-900"
              />
              <button
                type="button"
                onClick={async () => {
                  const res = await apiFetch('/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) });
                  if (res.demo_reset_token) setResetToken(res.demo_reset_token);
                  setResetMsg(res.message);
                }}
                className="rounded-lg bg-blue-600 px-3 py-1.5 font-medium text-white"
              >
                Get Token
              </button>
            </div>
            {resetToken && (
              <div className="space-y-2">
                <input
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  placeholder="Reset token"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-slate-900"
                />
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="New password (min 8 chars)"
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-slate-900"
                />
                <button
                  type="button"
                  onClick={async () => {
                    await apiFetch('/auth/reset-password', { method: 'POST', body: JSON.stringify({ token: resetToken, new_password: newPassword }) });
                    setResetMsg('Password updated! You can sign in now.');
                  }}
                  className="w-full rounded-lg bg-emerald-600 py-1.5 font-semibold text-white"
                >
                  Confirm New Password
                </button>
              </div>
            )}
            {resetMsg && <div className="font-medium text-emerald-700">{resetMsg}</div>}
          </div>
        )}
      </div>
    </div>
  );
};

export const SignUpPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [lang, setLang] = useState<Language>('en');
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await register(email, fullName, password, lang);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Registration failed');
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-14">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-slate-900">Create SmartBuy AI Account</h1>
        <p className="mt-1 text-sm text-slate-500">Personalized price alerts, offer stacking, and purchase protection.</p>

        {error && <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">{error}</div>}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Full Name</label>
            <input type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Email</label>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Password (min 8 chars)</label>
            <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Preferred Language (12 Supported)</label>
            <select value={lang} onChange={(e) => setLang(e.target.value as Language)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900">
              {SUPPORTED_LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>{l.name} ({l.nativeName})</option>
              ))}
            </select>
          </div>
          <button type="submit" className="w-full rounded-xl bg-blue-600 py-2.5 text-sm font-semibold text-white hover:bg-blue-700">
            Create Account
          </button>
        </form>
        <p className="mt-4 text-center text-xs text-slate-500">
          Already registered? <Link to="/login" className="font-semibold text-blue-600 hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
};
