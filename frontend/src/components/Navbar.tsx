import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Bell,
  Bookmark,
  Bot,
  Calculator,
  Camera,
  GitCompare,
  Headphones,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  PlayCircle,
  Search,
  ShieldCheck,
  Sparkles,
  User,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AI_MODE_OPTIONS, AIModeSlug, Language, SUPPORTED_LANGUAGES, t } from '../utils/i18n';

export const Navbar: React.FC = () => {
  const { user, language, setLanguage, aiMode, setAiMode, setVoiceOpen, unreadNotifications, logout } = useAuth();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [headerQuery, setHeaderQuery] = useState('');

  const navItems = [
    { to: '/', label: t(language, 'explore'), icon: Search },
    { to: '/dashboard', label: t(language, 'dashboard'), icon: LayoutDashboard },
    { to: '/compare', label: t(language, 'compare'), icon: GitCompare },
    { to: '/videos', label: t(language, 'videos'), icon: PlayCircle },
    { to: '/assistant', label: t(language, 'assistant'), icon: Bot },
    { to: '/support', label: t(language, 'support'), icon: Headphones },
    { to: '/budget', label: t(language, 'budget'), icon: Calculator },
  ];

  const handleHeaderSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!headerQuery.trim()) {
      navigate('/');
      return;
    }
    navigate(`/?q=${encodeURIComponent(headerQuery.trim())}`);
  };

  return (
    <header className="sticky top-0 z-50 border-b border-slate-800 bg-slate-950/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-4 py-2.5">
        <Link to="/" className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-violet-600 text-white shadow-lg shadow-blue-600/20">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-white sm:text-base">SmartBuy AI</div>
            <div className="hidden text-[10px] text-slate-400 md:block">{t(language, 'tagline')}</div>
          </div>
        </Link>

        {/* Compact Global Search Bar with Mic & Camera Icons */}
        <form onSubmit={handleHeaderSearch} className="order-3 flex w-full items-center gap-1.5 lg:order-2 lg:w-80">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              aria-label="Global AI Search"
              value={headerQuery}
              onChange={(e) => setHeaderQuery(e.target.value)}
              placeholder="Search or ask in ₹..."
              className="w-full rounded-lg border border-slate-700 bg-slate-900 py-1.5 pl-8 pr-16 text-xs text-white placeholder-slate-400 focus:border-blue-500 focus:outline-none"
            />
            <div className="absolute right-1.5 top-1 flex items-center gap-1">
              <button
                type="button"
                onClick={() => setVoiceOpen(true)}
                aria-label="Voice Command Assistant"
                title="Voice Command"
                className="rounded p-1 text-slate-300 hover:bg-slate-800 hover:text-blue-400"
              >
                <Mic className="h-3.5 w-3.5" />
              </button>
              <Link
                to="/scan"
                aria-label="Live Camera Object Check"
                title="Camera Scan"
                className="rounded p-1 text-slate-300 hover:bg-slate-800 hover:text-violet-400"
              >
                <Camera className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </form>

        <nav className="order-2 hidden items-center gap-0.5 xl:order-3 xl:flex">
          {navItems.map(({ to, label, icon: Icon }) => {
            const active = pathname === to;
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-medium transition ${
                  active ? 'bg-blue-600/20 text-blue-300' : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </Link>
            );
          })}
          {user?.role === 'admin' && (
            <Link
              to="/admin"
              className={`flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-medium transition ${
                pathname === '/admin' ? 'bg-amber-500/20 text-amber-300' : 'text-amber-400 hover:bg-slate-800'
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              {t(language, 'admin')}
            </Link>
          )}
        </nav>

        <div className="order-2 flex items-center gap-1.5 lg:order-4">
          {/* AI-Mode Selector */}
          <select
            aria-label="AI Mode"
            value={aiMode}
            onChange={(e) => setAiMode(e.target.value as AIModeSlug)}
            title="Active AI Mode"
            className="hidden rounded-lg border border-violet-500/40 bg-slate-900 px-2 py-1 text-[11px] font-medium text-violet-200 focus:border-violet-400 focus:outline-none sm:block"
          >
            {AI_MODE_OPTIONS.map((m) => (
              <option key={m.slug} value={m.slug}>
                {m.label}
              </option>
            ))}
          </select>

          {/* 12-Language Selector */}
          <select
            aria-label="Language"
            value={language}
            onChange={(e) => setLanguage(e.target.value as Language)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-200 focus:border-blue-500 focus:outline-none"
          >
            {SUPPORTED_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>
                {l.code.toUpperCase()} • {l.nativeName}
              </option>
            ))}
          </select>

          <Link
            to="/alerts"
            aria-label="Wishlist & Price Alerts"
            title={t(language, 'alerts')}
            className="relative rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:border-blue-500 hover:text-white"
          >
            <Bookmark className="h-3.5 w-3.5" />
          </Link>

          <Link
            to="/dashboard"
            aria-label="Notifications"
            title="Notifications"
            className="relative rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:border-blue-500 hover:text-white"
          >
            <Bell className="h-3.5 w-3.5" />
            {unreadNotifications > 0 && (
              <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[9px] font-bold text-white">
                {unreadNotifications}
              </span>
            )}
          </Link>

          {user ? (
            <div className="flex items-center gap-1.5">
              <Link
                to="/profile"
                className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-200 hover:border-blue-500"
              >
                <User className="h-3.5 w-3.5 text-blue-400" />
                <span className="hidden sm:inline">{user.full_name.split(' ')[0]}</span>
              </Link>
              <button
                onClick={logout}
                aria-label={t(language, 'logout')}
                title={t(language, 'logout')}
                className="rounded-lg border border-slate-700 p-1.5 text-slate-400 hover:border-rose-500/50 hover:text-rose-400"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-1">
              <Link to="/login" className="rounded-lg px-2.5 py-1 text-[11px] font-medium text-slate-300 hover:text-white">
                {t(language, 'login')}
              </Link>
              <Link to="/signup" className="rounded-lg bg-blue-600 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-blue-500">
                {t(language, 'signup')}
              </Link>
            </div>
          )}

          <button
            onClick={() => setMobileOpen((v) => !v)}
            aria-label="Toggle Menu"
            className="rounded-lg border border-slate-700 p-1.5 text-slate-300 xl:hidden"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-slate-800 bg-slate-950 px-4 py-3 xl:hidden">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {navItems.map(({ to, label, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium ${
                  pathname === to ? 'bg-blue-600/20 text-blue-300' : 'bg-slate-900 text-slate-300'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </Link>
            ))}
            <Link to="/scan" onClick={() => setMobileOpen(false)} className="flex items-center gap-2 rounded-lg bg-violet-600/20 px-3 py-2 text-xs font-medium text-violet-200">
              <Camera className="h-3.5 w-3.5" /> {t(language, 'scan')}
            </Link>
            <Link to="/events" onClick={() => setMobileOpen(false)} className="flex items-center gap-2 rounded-lg bg-slate-900 px-3 py-2 text-xs font-medium text-slate-300">
              <Sparkles className="h-3.5 w-3.5" /> {t(language, 'events')}
            </Link>
            <Link to="/purchases" onClick={() => setMobileOpen(false)} className="flex items-center gap-2 rounded-lg bg-slate-900 px-3 py-2 text-xs font-medium text-slate-300">
              <ShieldCheck className="h-3.5 w-3.5" /> {t(language, 'purchases')}
            </Link>
            {user?.role === 'admin' && (
              <Link to="/admin" onClick={() => setMobileOpen(false)} className="flex items-center gap-2 rounded-lg bg-amber-500/10 px-3 py-2 text-xs font-medium text-amber-300">
                <ShieldCheck className="h-3.5 w-3.5" /> {t(language, 'admin')}
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
};
