import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Bot, Calculator, Calendar, Camera, ExternalLink, GitCompare, Mic, Play, PlayCircle, Send, ShieldCheck, Trash2, Upload } from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { AI_MODE_OPTIONS, AIModeSlug, formatINR } from '../utils/i18n';

export const ComparePage: React.FC = () => {
  const { user } = useAuth();
  const [products, setProducts] = useState<any[]>([]);
  const [selected, setSelected] = useState<number[]>([]);
  const [compared, setCompared] = useState<any[]>([]);
  const [savedList, setSavedList] = useState<any[]>([]);
  const [saveTitle, setSaveTitle] = useState('');
  const [saveMsg, setSaveMsg] = useState('');

  const loadSaved = () => {
    if (user) {
      apiFetch<{ saved: any[] }>('/comparisons/saved').then((r) => setSavedList(r.saved)).catch(() => {});
    }
  };

  useEffect(() => {
    apiFetch<{ items: any[] }>('/products').then((r) => {
      setProducts(r.items);
      if (r.items.length >= 2) {
        const init = [r.items[0].id, r.items[1].id];
        setSelected(init);
        apiFetch<{ products: any[] }>(`/comparison?ids=${init.join(',')}`).then((c) => setCompared(c.products));
      }
    });
    loadSaved();
  }, [user]);

  const loadComparison = (ids: number[]) => {
    setSelected(ids);
    if (ids.length > 0) {
      apiFetch<{ products: any[] }>(`/comparison?ids=${ids.join(',')}`).then((c) => setCompared(c.products));
    } else {
      setCompared([]);
    }
  };

  const toggle = (id: number) => {
    const next = selected.includes(id) ? selected.filter((x) => x !== id) : [...selected.slice(-2), id];
    loadComparison(next);
  };

  const handleSave = async () => {
    if (!user) return setSaveMsg('Please sign in to save comparisons.');
    if (selected.length < 2) return setSaveMsg('Select at least 2 products.');
    const title = saveTitle.trim() || compared.map((c) => c.product.brand).join(' vs ');
    await apiFetch('/comparisons/saved', {
      method: 'POST',
      body: JSON.stringify({ title, product_ids: selected }),
    });
    setSaveTitle('');
    setSaveMsg('Comparison saved!');
    loadSaved();
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="flex items-center gap-2 text-xl font-bold text-slate-900"><GitCompare className="h-5 w-5 text-blue-600" /> Side-by-Side Product Comparison</h1>
          <div className="flex items-center gap-2">
            <input
              value={saveTitle}
              onChange={(e) => setSaveTitle(e.target.value)}
              placeholder="Comparison title..."
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900"
            />
            <button onClick={handleSave} className="flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700">
              <Bookmark className="h-3.5 w-3.5" /> Save
            </button>
          </div>
        </div>
        {saveMsg && <div className="mt-2 text-xs font-medium text-emerald-700">{saveMsg}</div>}
        <div className="mt-3 flex flex-wrap gap-2">
          {products.map((p) => (
            <button
              key={p.id}
              onClick={() => toggle(p.id)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${selected.includes(p.id) ? 'border-blue-600 bg-blue-50 text-blue-700' : 'border-slate-300 text-slate-600'}`}
            >
              {p.name.slice(0, 32)}
            </button>
          ))}
        </div>
      </div>

      {compared.length > 0 && (
        <div className="grid gap-6 md:grid-cols-3">
          {compared.map((c) => (
            <div key={c.product.id} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
              <img src={c.product.image_url} alt={c.product.name} className="h-40 w-full rounded-xl object-cover" />
              <Link to={`/products/${c.product.id}`} className="block text-sm font-bold text-slate-900 hover:text-blue-700">{c.product.name}</Link>
              <div className="flex justify-between"><span>Lowest Price</span><strong className="text-blue-700">{formatINR(c.listings?.[0]?.current_price)}</strong></div>
              <div className="flex justify-between"><span>SmartBuy Score</span><strong>{c.smartbuy_score.overall_score}/100</strong></div>
              <div className="flex justify-between"><span>Buy or Wait</span><strong>{c.buy_or_wait.verdict}</strong></div>
              <div className="flex justify-between"><span>Deal Authenticity</span><strong>{c.deal_authenticity.authenticity_score}/100</strong></div>
              <div className="flex justify-between"><span>Review Trust</span><strong>{c.review_intelligence.trust_score}/100</strong></div>
              <div className="flex justify-between"><span>Warranty</span><strong>{c.product.warranty_months} months</strong></div>
              <div className="flex justify-between"><span>3-Yr Net TCO</span><strong>{formatINR(c.total_cost_of_ownership?.breakdown_inr?.net_tco)}</strong></div>
              <div className="border-t border-slate-100 pt-2">
                <div className="mb-1 font-semibold text-slate-500">Key Specs</div>
                {c.product.specifications?.slice(0, 4).map((s: any, idx: number) => (
                  <div key={idx} className="flex justify-between text-[11px] text-slate-700">
                    <span>{s.key}</span><span>{s.value}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {savedList.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="mb-3 text-base font-bold text-slate-900">Saved Comparisons</h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {savedList.map((sc) => (
              <div key={sc.id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <button onClick={() => loadComparison(sc.product_ids)} className="text-left font-semibold text-blue-700 hover:underline">
                  {sc.title} ({sc.product_ids.length} items)
                </button>
                <button
                  onClick={async () => {
                    await apiFetch(`/comparisons/saved/${sc.id}`, { method: 'DELETE' });
                    loadSaved();
                  }}
                  className="text-rose-600 hover:text-rose-500"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export const VideoHubPage: React.FC = () => {
  const [videos, setVideos] = useState<any[]>([]);
  const [filter, setFilter] = useState('');

  useEffect(() => {
    const qs = filter ? `?video_type=${filter}` : '';
    apiFetch<{ videos: any[] }>(`/videos${qs}`).then((r) => setVideos(r.videos)).catch(() => {});
  }, [filter]);

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900"><PlayCircle className="h-6 w-6 text-blue-600" /> Expert & Unboxing Video Hub</h1>
          <p className="text-xs text-slate-500">Authorized links to creator reviews, unboxings, and long-term usage reports.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            { id: '', label: 'All Videos' },
            { id: 'expert_review', label: 'Expert Reviews' },
            { id: 'unboxing', label: 'Unboxings' },
            { id: 'long_term', label: 'Long-Term Usage' },
          ].map((f) => (
            <button
              key={f.id}
              onClick={() => setFilter(f.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${filter === f.id ? 'bg-blue-600 text-white' : 'border border-slate-200 bg-white text-slate-700'}`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {videos.map((v) => (
          <div key={v.id} className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
            <div>
              <span className="rounded bg-blue-100 px-2 py-0.5 text-[10px] font-bold uppercase text-blue-800">
                {v.video_type.replace('_', ' ')}
              </span>
              <h2 className="mt-2 text-sm font-bold text-slate-900">{v.title}</h2>
              <div className="mt-1 text-slate-500">{v.creator} • {v.source} • {v.duration}</div>
            </div>
            <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
              <Link to={`/products/${v.product_id}`} className="font-semibold text-blue-700 hover:underline">View Product Intelligence</Link>
              <a href={v.video_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 font-medium text-white hover:bg-blue-600">
                Watch <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const AssistantPage: React.FC = () => {
  const { language, user, aiMode, setAiMode, setVoiceOpen } = useAuth();
  const [messages, setMessages] = useState<{ role: string; text: string; mode?: string; evidence?: any[] }[]>([
    { role: 'assistant', text: 'Select an AI Mode below and ask about products, prices, Buy/Wait timing, specs, offers, or gift picks in INR (₹).' },
  ]);
  const [sessionToken, setSessionToken] = useState<string | undefined>(undefined);
  const [convs, setConvs] = useState<any[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  const loadConversations = () => {
    if (user) {
      apiFetch<{ conversations: any[] }>('/ai/conversations').then((r) => setConvs(r.conversations)).catch(() => {});
    }
  };

  useEffect(() => {
    loadConversations();
  }, [user]);

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const q = input;
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', text: q }]);
    setSending(true);
    try {
      const res = await apiFetch('/ai/chat', {
        method: 'POST',
        body: JSON.stringify({ message: q, mode: aiMode, language, session_token: sessionToken }),
      });
      if (res.session_token) setSessionToken(res.session_token);
      setMessages((prev) => [...prev, { role: 'assistant', text: res.reply, mode: res.mode, evidence: res.evidence }]);
      loadConversations();
    } finally {
      setSending(false);
    }
  };

  const activeMeta = AI_MODE_OPTIONS.find((m) => m.slug === aiMode) || AI_MODE_OPTIONS[0];

  return (
    <div className="mx-auto grid max-w-7xl gap-6 px-4 py-8 lg:grid-cols-4">
      <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
        <div>
          <h2 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">AI Modes (9 Active)</h2>
          <div className="space-y-1">
            {AI_MODE_OPTIONS.map((m) => (
              <button
                key={m.slug}
                onClick={() => setAiMode(m.slug as AIModeSlug)}
                className={`w-full rounded-lg px-3 py-2 text-left text-xs transition ${
                  aiMode === m.slug ? 'bg-blue-600 text-white shadow-xs' : 'bg-slate-50 text-slate-700 hover:bg-slate-100'
                }`}
              >
                <div className="font-bold">{m.label}</div>
                <div className={`text-[10px] ${aiMode === m.slug ? 'text-blue-100' : 'text-slate-500'}`}>{m.shortDesc}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="border-t border-slate-100 pt-3">
          <h2 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">Saved Sessions</h2>
          {convs.length === 0 ? (
            <p className="text-xs text-slate-400">Your conversations are saved automatically when signed in.</p>
          ) : (
            <ul className="space-y-1.5 text-xs">
              {convs.map((c) => (
                <li key={c.id} className="flex items-center justify-between gap-2 rounded-lg bg-slate-50 px-2.5 py-2 text-slate-700">
                  <span className="truncate font-medium">{c.title}</span>
                  <button
                    onClick={async () => {
                      await apiFetch(`/ai/conversations/${c.session_token}`, { method: 'DELETE' });
                      loadConversations();
                    }}
                    title="Delete session"
                    className="text-rose-500 hover:text-rose-700"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="flex h-[78vh] flex-col rounded-2xl border border-slate-200 bg-white shadow-xs lg:col-span-3">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-t-2xl border-b border-slate-200 bg-slate-900 p-4 text-white">
          <div>
            <h1 className="flex items-center gap-2 text-lg font-bold">
              <Bot className="h-5 w-5 text-blue-400" /> AI Shopping Assistant
              <span className="rounded-full bg-violet-600/30 px-2.5 py-0.5 text-[11px] font-semibold text-violet-200">{activeMeta.label}</span>
            </h1>
            <p className="text-xs text-slate-300">Strict database grounding • Cites verified/demo status • Speaks {language.toUpperCase()}</p>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={() => setVoiceOpen(true)} className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-blue-300 hover:border-blue-500">
              <Mic className="h-3.5 w-3.5" /> Voice
            </button>
            <Link to="/scan" className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-violet-300 hover:border-violet-500">
              <Camera className="h-3.5 w-3.5" /> Camera
            </Link>
          </div>
        </div>
        <div className="flex-1 space-y-4 overflow-y-auto bg-slate-50 p-4">
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-xs leading-relaxed whitespace-pre-line ${m.role === 'user' ? 'bg-blue-600 text-white' : 'border border-slate-200 bg-white text-slate-800 shadow-xs'}`}>
                {m.text}
                {m.evidence && m.evidence.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {m.evidence.map((ev: any) => (
                      <Link key={ev.id || ev.product_id} to={`/products/${ev.id || ev.product_id}`} className="rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-blue-700 hover:bg-blue-100">
                        View {ev.name || 'Product'} ({formatINR(ev.lowest_price)})
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
        <form onSubmit={send} className="flex gap-2 border-t border-slate-200 p-4">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={`Ask in ${activeMeta.label}: "What is RAM?" or "Best smartphone under ₹25,000"`}
            className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none"
          />
          <button type="submit" disabled={sending} className="rounded-xl bg-blue-600 px-4 py-2 text-white hover:bg-blue-700">
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
};

export const BudgetOptimizerPage: React.FC = () => {
  const [budget, setBudget] = useState(85000);
  const [prompt, setPrompt] = useState('I need a laptop, mouse and headphones');
  const [result, setResult] = useState<any>(null);

  const run = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch('/budget/optimize', {
      method: 'POST',
      body: JSON.stringify({ total_budget_inr: Number(budget), prompt }),
    });
    setResult(res);
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="flex items-center gap-2 text-xl font-bold text-slate-900"><Calculator className="h-5 w-5 text-blue-600" /> AI Budget Optimizer</h1>
        <form onSubmit={run} className="mt-4 grid gap-3 sm:grid-cols-3">
          <input type="number" value={budget} onChange={(e) => setBudget(Number(e.target.value))} className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900" />
          <input value={prompt} onChange={(e) => setPrompt(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 sm:col-span-2" />
          <button type="submit" className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white sm:col-span-3 hover:bg-blue-700">Optimize Combination</button>
        </form>
      </div>

      {result && (
        <div className="space-y-4">
          {result.message && <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">{result.message}</div>}
          {result.combinations?.map((c: any, idx: number) => (
            <div key={idx} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900">{c.label}</h2>
                <span className="text-base font-extrabold text-emerald-700">Total: {formatINR(c.total_cost)}</span>
              </div>
              {c.explanation && <p className="mt-1 text-xs text-slate-500">{c.explanation}</p>}
              <div className="mt-3 grid gap-3 sm:grid-cols-3">
                {c.items.map((it: any) => (
                  <Link key={it.id} to={`/products/${it.id}`} className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs hover:border-blue-500">
                    <div className="font-bold text-slate-900">{it.name}</div>
                    <div className="mt-1 font-semibold text-blue-700">{formatINR(it.lowest_price)}</div>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export const SaleCalendarPage: React.FC = () => {
  const [events, setEvents] = useState<any[]>([]);
  useEffect(() => {
    apiFetch<any[]>('/events/sales').then(setEvents);
  }, []);

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900"><Calendar className="h-6 w-6 text-blue-600" /> India Sale & Price Event Intelligence</h1>
      <div className="grid gap-4 sm:grid-cols-2">
        {events.map((ev) => (
          <div key={ev.id} className="rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900">{ev.name}</h2>
              <span className="rounded-full bg-blue-100 px-2.5 py-0.5 text-[11px] font-semibold text-blue-800">{ev.typical_month}</span>
            </div>
            <p className="mt-2 text-slate-600">{ev.historical_trend_note}</p>
            <div className="mt-3 text-[11px] text-slate-500">
              Date Status: {ev.is_date_verified ? 'Confirmed Official Dates' : 'Estimated Seasonal Window (Official dates not yet announced)'}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const AdminPage: React.FC = () => {
  const { user } = useAuth();
  const [overview, setOverview] = useState<any>(null);
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [users, setUsers] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [reviews, setReviews] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [matches, setMatches] = useState<any[]>([]);
  const [feedbackData, setFeedbackData] = useState<any>({ feedback: [], data_reports: [] });
  const [supportContacts, setSupportContacts] = useState<any[]>([]);
  const [scanQuality, setScanQuality] = useState<any>(null);
  const [csvImport, setCsvImport] = useState('name,slug,model_number,brand,category_slug,gtin,price,mrp,platform_code\nSample USB-C Hub,sample-usbc-hub,HUB-01,Logitech,accessories,8909999000011,1999,2999,amazon_in');
  const [tab, setTab] = useState<'overview' | 'import' | 'matches' | 'feedback' | 'support' | 'weights' | 'users' | 'alerts' | 'reviews' | 'logs'>('overview');
  const [statusMsg, setStatusMsg] = useState('');
  const [error, setError] = useState('');

  const loadAdmin = async () => {
    try {
      const [ov, us, al, rv, lg, mt, fb, sc, sq] = await Promise.all([
        apiFetch('/admin/overview'),
        apiFetch('/admin/users'),
        apiFetch('/admin/alerts'),
        apiFetch('/admin/reviews'),
        apiFetch('/admin/audit-logs'),
        apiFetch('/admin/product-matches'),
        apiFetch('/admin/feedback'),
        apiFetch('/admin/support-contacts'),
        apiFetch('/admin/scan-quality'),
      ]);
      setOverview(ov);
      setWeights(ov.smartbuy_weights || {});
      setUsers(us.users || []);
      setAlerts(al.alerts || []);
      setReviews(rv.reviews || []);
      setLogs(lg.logs || []);
      setMatches(mt.matches || []);
      setFeedbackData(fb || { feedback: [], data_reports: [] });
      setSupportContacts(sc.contacts || []);
      setScanQuality(sq);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    if (user?.role === 'admin') loadAdmin();
  }, [user]);

  if (!user || user.role !== 'admin') {
    return <div className="p-10 text-center font-semibold text-rose-600">Administrator access required.</div>;
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900"><ShieldCheck className="h-6 w-6 text-amber-500" /> Admin V2 Governance & Operations</h1>
        <button
          onClick={async () => {
            const res = await apiFetch('/admin/workers/evaluate-alerts', { method: 'POST' });
            setStatusMsg(`Alert worker completed: evaluated ${res.evaluated}, triggered ${res.triggered}.`);
            loadAdmin();
          }}
          className="flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
        >
          <Play className="h-3.5 w-3.5" /> Run Price Alert Worker
        </button>
      </div>

      {error && <div className="text-xs text-rose-600">{error}</div>}
      {statusMsg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">{statusMsg}</div>}

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {(['overview', 'import', 'matches', 'feedback', 'support', 'weights', 'users', 'alerts', 'reviews', 'logs'] as const).map((tb) => (
          <button
            key={tb}
            onClick={() => setTab(tb)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize ${tab === tb ? 'bg-blue-600 text-white' : 'border border-slate-200 bg-white text-slate-700'}`}
          >
            {tb === 'weights' ? 'Score Weights' : tb === 'import' ? 'Bulk Import' : tb}
          </button>
        ))}
      </div>

      {tab === 'overview' && overview && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
            {Object.entries(overview.counts).map(([k, v]: any) => (
              <div key={k} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                <div className="text-[11px] capitalize text-slate-500">{k.replace(/_/g, ' ')}</div>
                <div className="mt-1 text-xl font-extrabold text-slate-900">{v}</div>
              </div>
            ))}
          </div>
          {scanQuality && (
            <div className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs sm:grid-cols-4">
              <div><div className="text-slate-500">Camera Scans</div><div className="text-lg font-extrabold text-slate-900">{scanQuality.total_scans}</div></div>
              <div><div className="text-slate-500">Confirmed Scan Matches</div><div className="text-lg font-extrabold text-emerald-700">{scanQuality.confirmed_scan_matches}</div></div>
              <div><div className="text-slate-500">Outbound Affiliate Clicks</div><div className="text-lg font-extrabold text-blue-700">{scanQuality.outbound_affiliate_clicks}</div></div>
              <div><div className="text-slate-500">Privacy Compliance</div><div className="font-semibold text-emerald-700">{scanQuality.privacy_compliance}</div></div>
            </div>
          )}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <h2 className="mb-3 text-base font-bold text-slate-900">Marketplace Connector Health ({overview.connectors.length} Adapters • Cache: {overview.cache_backend})</h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {overview.connectors.map((c: any) => (
                <div key={c.platform_code} className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
                  <div className="font-bold text-slate-900">{c.platform_name}</div>
                  <div className="mt-1 font-medium text-emerald-700">Status: {c.status}</div>
                  <div className="text-slate-500">Mode: {c.mode}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'import' && (
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900"><Upload className="h-4 w-4 text-blue-600" /> CSV Catalog Bulk Import & Duplicate Check</h2>
          <textarea rows={5} value={csvImport} onChange={(e) => setCsvImport(e.target.value)} className="w-full rounded-xl border border-slate-300 bg-slate-50 p-3 font-mono text-[11px] text-slate-900" />
          <button
            onClick={async () => {
              const res = await apiFetch('/admin/products/import', { method: 'POST', body: JSON.stringify({ format: 'csv', csv_text: csvImport }) });
              setStatusMsg(`Imported ${res.imported} item(s), skipped ${res.skipped_duplicates} duplicates.`);
              loadAdmin();
            }}
            className="rounded-xl bg-blue-600 px-4 py-2 font-semibold text-white hover:bg-blue-700"
          >
            Run CSV Import
          </button>
        </div>
      )}

      {tab === 'matches' && (
        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
          <h2 className="mb-2 text-base font-bold text-slate-900">Cross-Platform Product Matching Queue</h2>
          {matches.map((m) => (
            <div key={m.id} className="flex items-center justify-between rounded-lg bg-slate-50 p-3">
              <span>Product #{m.source_product_id} ↔ Product #{m.candidate_product_id} • On: {m.matched_on} • Conf: {Math.round(m.confidence * 100)}% • Status: <strong>{m.status}</strong></span>
              <div className="flex gap-2">
                <button onClick={async () => { await apiFetch(`/admin/product-matches/${m.id}/resolve?status=approved`, { method: 'POST' }); loadAdmin(); }} className="rounded bg-emerald-600 px-2.5 py-1 text-white">Approve</button>
                <button onClick={async () => { await apiFetch(`/admin/product-matches/${m.id}/resolve?status=rejected`, { method: 'POST' }); loadAdmin(); }} className="rounded bg-rose-600 px-2.5 py-1 text-white">Reject</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'feedback' && (
        <div className="grid gap-6 md:grid-cols-2">
          <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
            <h2 className="text-base font-bold text-slate-900">User Feedback Tickets</h2>
            {feedbackData.feedback?.map((f: any) => (
              <div key={f.ticket_code} className="flex items-center justify-between rounded-lg bg-slate-50 p-3">
                <div><strong>{f.ticket_code}</strong>: {f.subject} ({f.status})</div>
                <button onClick={async () => { await apiFetch(`/admin/feedback/${f.ticket_code}?status=resolved`, { method: 'PATCH' }); loadAdmin(); }} className="rounded bg-blue-600 px-2.5 py-1 text-white">Mark Resolved</button>
              </div>
            ))}
          </div>
          <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
            <h2 className="text-base font-bold text-slate-900">Incorrect Data Reports</h2>
            {feedbackData.data_reports?.map((d: any) => (
              <div key={d.id} className="rounded-lg bg-slate-50 p-3">
                <strong>[{d.entity_type}]</strong> ID #{d.entity_id} — {d.reason} ({d.status})
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'support' && (
        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
          <h2 className="mb-2 text-base font-bold text-slate-900">Support Directory Verification Queue</h2>
          {supportContacts.map((c) => (
            <div key={c.id} className="flex items-center justify-between rounded-lg bg-slate-50 p-3">
              <div><strong>{c.entity_name}</strong> ({c.channel_type}) • {c.data_status} • Stale Reports: {c.stale_reports}</div>
              <button onClick={async () => { await apiFetch(`/admin/support-contacts/${c.id}/verify`, { method: 'POST' }); loadAdmin(); setStatusMsg(`Verified ${c.entity_name}`); }} className="rounded bg-emerald-600 px-3 py-1 font-semibold text-white">Verify Now</button>
            </div>
          ))}
        </div>
      )}

      {tab === 'weights' && (
        <div className="max-w-xl space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
          <h2 className="text-base font-bold text-slate-900">Configure Global SmartBuy Score Weights</h2>
          {Object.entries(weights).map(([k, val]) => (
            <div key={k} className="flex items-center justify-between gap-4">
              <label className="capitalize text-slate-700">{k.replace('_', ' ')}</label>
              <input
                type="number"
                step="0.05"
                min="0"
                max="1"
                value={val}
                onChange={(e) => setWeights({ ...weights, [k]: Number(e.target.value) })}
                className="w-28 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-slate-900"
              />
            </div>
          ))}
          <button
            onClick={async () => {
              await apiFetch('/admin/scoring-weights', { method: 'PUT', body: JSON.stringify({ weights }) });
              setStatusMsg('Global SmartBuy Score weights updated.');
            }}
            className="rounded-xl bg-blue-600 px-4 py-2 font-semibold text-white hover:bg-blue-700"
          >
            Save Weights
          </button>
        </div>
      )}

      {tab === 'users' && (
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
          <table className="w-full text-left">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr><th className="py-2">Name</th><th className="py-2">Email</th><th className="py-2">Role</th><th className="py-2">Lang</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}><td className="py-2 font-medium text-slate-900">{u.full_name}</td><td className="py-2">{u.email}</td><td className="py-2 font-semibold uppercase text-blue-700">{u.role}</td><td className="py-2">{u.preferred_language}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'alerts' && (
        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
          {alerts.map((a) => (
            <div key={a.id} className="flex justify-between rounded-lg bg-slate-50 p-3">
              <span>Alert #{a.id} • User #{a.user_id} • Product #{a.product_id} ({a.condition_type})</span>
              <span>Target: {formatINR(a.target_price)} • Triggered: {a.triggered_count}x</span>
            </div>
          ))}
        </div>
      )}

      {tab === 'reviews' && (
        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
          {reviews.map((r) => (
            <div key={r.id} className="flex items-center justify-between rounded-lg bg-slate-50 p-3">
              <div>
                <span className="font-bold text-slate-900">{r.title}</span> ({r.rating}★ by {r.author_alias})
                <span className="ml-2 text-slate-500">Product #{r.product_id} • {r.verified_purchase ? 'Verified' : 'Unverified'}</span>
              </div>
              <button
                onClick={async () => {
                  await apiFetch(`/admin/reviews/${r.id}`, { method: 'DELETE' });
                  setStatusMsg(`Removed review #${r.id}`);
                  loadAdmin();
                }}
                className="text-rose-600 hover:underline"
              >
                Remove
              </button>
            </div>
          ))}
        </div>
      )}

      {tab === 'logs' && (
        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
          {logs.map((l) => (
            <div key={l.id} className="flex justify-between rounded-lg bg-slate-50 p-3">
              <span className="font-bold text-amber-700">{l.action}</span>
              <span className="text-slate-500">{l.resource_type} #{l.resource_id || '-'} • {l.created_at}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
