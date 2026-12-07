import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, Bookmark, Pause, Play, ShoppingBag, Trash2 } from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { AI_MODE_OPTIONS, formatINR, SUPPORTED_LANGUAGES } from '../utils/i18n';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [dash, setDash] = useState<any>(null);
  const [products, setProducts] = useState<any[]>([]);
  const [notifs, setNotifs] = useState<any[]>([]);

  useEffect(() => {
    apiFetch('/products?limit=6').then((r) => setProducts(r.items)).catch(() => {});
    if (user) {
      apiFetch('/dashboard').then(setDash).catch(() => {});
      apiFetch('/notifications').then((r) => setNotifs(r.notifications)).catch(() => {});
    }
  }, [user]);

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{user ? `Welcome, ${user.full_name}` : 'SmartBuy AI Dashboard'}</h1>
          <p className="text-sm text-slate-500">Your personalized shopping intelligence overview.</p>
        </div>
        {!user && (
          <Link to="/login" className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">
            Sign in for Personal Alerts & Watchlist
          </Link>
        )}
      </div>

      {dash && (
        <div className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-xs text-slate-500">Watchlist Items</div>
            <div className="mt-1 text-2xl font-extrabold text-slate-900">{dash.stats.watchlist_count}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-xs text-slate-500">Active Price Alerts</div>
            <div className="mt-1 text-2xl font-extrabold text-blue-600">{dash.stats.active_alerts}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-xs text-slate-500">Unread Notifications</div>
            <div className="mt-1 text-2xl font-extrabold text-emerald-600">{dash.stats.unread_notifications}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-xs text-slate-500">Saved Comparisons</div>
            <div className="mt-1 text-2xl font-extrabold text-violet-600">{dash.stats.saved_comparisons ?? 0}</div>
          </div>
        </div>
      )}

      {notifs.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="mb-3 text-base font-bold text-slate-900">Recent Notifications</h2>
          <div className="space-y-2">
            {notifs.slice(0, 5).map((n) => (
              <div key={n.id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <div>
                  <div className="font-bold text-slate-900">{n.title}</div>
                  <div className="text-slate-600">{n.message}</div>
                </div>
                {!n.is_read && (
                  <button
                    onClick={async () => {
                      await apiFetch(`/notifications/${n.id}/read`, { method: 'POST' });
                      setNotifs((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
                    }}
                    className="rounded bg-blue-100 px-2.5 py-1 font-semibold text-blue-700 hover:bg-blue-600 hover:text-white"
                  >
                    Mark Read
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h2 className="mb-4 text-base font-bold text-slate-900">Top Verified Deals & Recommendations</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {products.map((p) => (
            <Link key={p.id} to={`/products/${p.id}`} className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3 hover:border-blue-500">
              <img src={p.image_url} alt={p.name} className="h-16 w-16 rounded-lg object-cover" />
              <div className="min-w-0 flex-1">
                <div className="truncate text-xs font-bold text-slate-900">{p.name}</div>
                <div className="text-xs font-extrabold text-blue-700">{formatINR(p.lowest_price)}</div>
                <div className="text-[11px] text-slate-500">Score: {p.smartbuy_score}/100 • {p.verdict}</div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
};

export const AlertsWishlistPage: React.FC = () => {
  const { user } = useAuth();
  const [wishlist, setWishlist] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);

  const load = async () => {
    if (!user) return;
    const [w, a] = await Promise.all([apiFetch<{ items: any[] }>('/wishlist'), apiFetch<{ alerts: any[] }>('/alerts')]);
    setWishlist(w.items);
    setAlerts(a.alerts);
  };

  useEffect(() => {
    load();
  }, [user]);

  if (!user) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <p className="text-slate-600">Please sign in to manage your Watchlist and Price Alerts.</p>
        <Link to="/login" className="mt-4 inline-block rounded-xl bg-blue-600 px-5 py-2 text-xs font-semibold text-white">Sign In</Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="mb-4 flex items-center gap-2 text-xl font-bold text-slate-900"><Bell className="h-5 w-5 text-blue-600" /> Price Alerts</h1>
        {alerts.length === 0 ? (
          <p className="text-xs text-slate-500">No alerts yet. Open any product page to set a target price alert.</p>
        ) : (
          <div className="space-y-3">
            {alerts.map((a) => (
              <div key={a.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
                <div>
                  <Link to={`/products/${a.product_id}`} className="font-bold text-slate-900 hover:text-blue-600">{a.product_name}</Link>
                  <div className="mt-1 text-slate-600">
                    Condition: {a.condition_type} • Target: {formatINR(a.target_price)} • Triggered: {a.triggered_count}x
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={async () => {
                      await apiFetch(`/alerts/${a.id}`, { method: 'PATCH', body: JSON.stringify({ is_active: !a.is_active }) });
                      load();
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-slate-700 hover:border-blue-500"
                  >
                    {a.is_active ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                  </button>
                  <button
                    onClick={async () => {
                      await apiFetch(`/alerts/${a.id}`, { method: 'DELETE' });
                      load();
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-rose-600 hover:border-rose-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h2 className="mb-4 flex items-center gap-2 text-xl font-bold text-slate-900"><Bookmark className="h-5 w-5 text-emerald-600" /> Watchlist</h2>
        {wishlist.length === 0 ? (
          <p className="text-xs text-slate-500">Your watchlist is empty.</p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {wishlist.map((w) => (
              <div key={w.id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <Link to={`/products/${w.product_id}`} className="min-w-0 flex-1">
                  <div className="truncate font-bold text-slate-900">{w.product_name}</div>
                  <div className="font-semibold text-blue-700">Current: {formatINR(w.current_lowest_price)}</div>
                </Link>
                <button
                  onClick={async () => {
                    await apiFetch(`/wishlist/${w.id}`, { method: 'DELETE' });
                    load();
                  }}
                  className="ml-2 text-rose-600 hover:text-rose-500"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export const PurchasesPage: React.FC = () => {
  const { user } = useAuth();
  const [purchases, setPurchases] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [productId, setProductId] = useState('');
  const [platformCode, setPlatformCode] = useState('amazon_in');
  const [price, setPrice] = useState('');

  const load = async () => {
    apiFetch<{ items: any[] }>('/products').then((r) => {
      setProducts(r.items);
      if (r.items[0] && !productId) setProductId(String(r.items[0].id));
    });
    if (user) {
      apiFetch<{ purchases: any[] }>('/purchases').then((r) => setPurchases(r.purchases));
    }
  };

  useEffect(() => {
    load();
  }, [user]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/purchases', {
      method: 'POST',
      body: JSON.stringify({ product_id: Number(productId), platform_code: platformCode, purchase_price: Number(price) }),
    });
    setPrice('');
    load();
  };

  if (!user) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <p className="text-slate-600">Sign in to use Post-Purchase Price Guardian.</p>
        <Link to="/login" className="mt-4 inline-block rounded-xl bg-blue-600 px-5 py-2 text-xs font-semibold text-white">Sign In</Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="flex items-center gap-2 text-xl font-bold text-slate-900"><ShoppingBag className="h-5 w-5 text-blue-600" /> Post-Purchase Price Guardian</h1>
        <p className="mt-1 text-xs text-slate-500">Register your purchases to track subsequent price drops and review platform return/replacement policies.</p>

        <form onSubmit={handleAdd} className="mt-4 grid gap-3 sm:grid-cols-4">
          <select value={productId} onChange={(e) => setProductId(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 sm:col-span-2">
            {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          <select value={platformCode} onChange={(e) => setPlatformCode(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900">
            <option value="amazon_in">Amazon India</option>
            <option value="flipkart">Flipkart</option>
            <option value="croma">Croma</option>
            <option value="reliance_digital">Reliance Digital</option>
          </select>
          <div className="flex gap-2">
            <input type="number" required placeholder="Paid ₹" value={price} onChange={(e) => setPrice(e.target.value)} className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900" />
            <button type="submit" className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">Track</button>
          </div>
        </form>
      </div>

      <div className="space-y-3">
        {purchases.map((p) => (
          <div key={p.id} className="rounded-2xl border border-slate-200 bg-white p-4 text-xs shadow-xs">
            <div className="flex flex-wrap justify-between gap-2">
              <div className="font-bold text-slate-900">{p.product_name} ({p.platform_code})</div>
              <div className="text-slate-600">Paid: <strong>{formatINR(p.purchase_price)}</strong> • Current Lowest: <strong className="text-emerald-700">{formatINR(p.current_lowest_price)}</strong></div>
            </div>
            {p.price_drop_since_purchase > 0 && (
              <div className="mt-2 rounded-lg bg-amber-50 p-2 text-amber-900">
                Price dropped by {formatINR(p.price_drop_since_purchase)} since purchase. {p.policy_guidance}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export const ProfileSettingsPage: React.FC = () => {
  const { user, refreshUser, setLanguage, aiMode, setAiMode } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [persona, setPersona] = useState(user?.profile?.persona || 'student');
  const [cards, setCards] = useState<string>((user?.profile?.preferred_cards || []).join(', '));
  const [lang, setLang] = useState(user?.preferred_language || 'en');
  const [defaultMode, setDefaultMode] = useState(user?.profile?.default_ai_mode || aiMode || 'quick');
  const [saved, setSaved] = useState('');

  if (!user) return <div className="p-10 text-center text-slate-500">Please sign in to view settings.</div>;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/users/profile', {
      method: 'PUT',
      body: JSON.stringify({
        full_name: fullName,
        persona,
        preferred_language: lang,
        default_ai_mode: defaultMode,
        preferred_cards: cards.split(',').map((s) => s.trim().toUpperCase()).filter(Boolean),
      }),
    });
    setLanguage(lang as any);
    setAiMode(defaultMode as any);
    await refreshUser();
    setSaved('Profile & V2 preferences saved!');
  };

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <form onSubmit={handleSave} className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="text-xl font-bold text-slate-900">Profile, Language & AI Mode Preferences</h1>
        <div>
          <label className="block text-xs font-semibold text-slate-700">Full Name</label>
          <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700">Shopper Persona</label>
          <select value={persona} onChange={(e) => setPersona(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900">
            <option value="student">Student</option>
            <option value="professional">Working Professional</option>
            <option value="budget_conscious">Budget Conscious</option>
            <option value="tech_enthusiast">Technology Enthusiast</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700">Default AI Assistant Mode</label>
          <select value={defaultMode} onChange={(e) => setDefaultMode(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900">
            {AI_MODE_OPTIONS.map((m) => (
              <option key={m.slug} value={m.slug}>{m.label} — {m.shortDesc}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700">Bank Cards (comma-separated, e.g. HDFC, ICICI, SBI)</label>
          <input value={cards} onChange={(e) => setCards(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700">Language (12 Indian Languages incl. RTL Urdu)</label>
          <select value={lang} onChange={(e) => setLang(e.target.value as any)} className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900">
            {SUPPORTED_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>{l.name} ({l.nativeName})</option>
            ))}
          </select>
        </div>
        <button type="submit" className="rounded-xl bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-700">Save Changes</button>
        {saved && <span className="ml-3 text-xs font-semibold text-emerald-700">{saved}</span>}
      </form>
    </div>
  );
};
