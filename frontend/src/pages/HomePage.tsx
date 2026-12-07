import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Award,
  BookmarkPlus,
  Bot,
  Calculator,
  Calendar,
  Camera,
  ChevronLeft,
  ChevronRight,
  Flame,
  GitCompare,
  Headphones,
  Mic,
  PlayCircle,
  Search,
  SlidersHorizontal,
  Sparkles,
  TrendingDown,
  X,
} from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { formatINR, t } from '../utils/i18n';

interface ProductSummary {
  id: number;
  name: string;
  brand: string;
  category: string;
  category_slug: string;
  image_url: string;
  short_description: string;
  lowest_price: number;
  mrp?: number;
  discount_pct?: number;
  best_platform?: string;
  rating?: number;
  verdict?: string;
  smartbuy_score?: number;
  review_trust_score?: number;
  data_source_mode?: string;
  data_status?: string;
}

const EXAMPLE_QUERIES = [
  'gaming laptop under 80000 with 16GB RAM',
  'smartphone with 5G and 8GB RAM under 25000',
  'sasta 5 star inverter ac',
  'Sony ANC headphones or earbuds',
];

export const HomePage: React.FC = () => {
  const { language, user, setVoiceOpen } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();

  const [query, setQuery] = useState(searchParams.get('q') || '');
  const [selectedCat, setSelectedCat] = useState(searchParams.get('category') || '');
  const [platformFilter, setPlatformFilter] = useState(searchParams.get('platform') || '');
  const [maxPrice, setMaxPrice] = useState(searchParams.get('max_price') || '');
  const [minRating, setMinRating] = useState(searchParams.get('min_rating') || '');
  const [minScore, setMinScore] = useState(searchParams.get('min_score') || '');
  const [inStockOnly, setInStockOnly] = useState(searchParams.get('in_stock') === 'true');
  const [bankOfferOnly, setBankOfferOnly] = useState(searchParams.get('has_bank_offer') === 'true');
  const [recentDropOnly, setRecentDropOnly] = useState(searchParams.get('recent_drop') === 'true');
  const [verifiedOnly, setVerifiedOnly] = useState(searchParams.get('verified_only') === 'true');
  const [specFilters, setSpecFilters] = useState<Record<string, string>>({});
  const [sortBy, setSortBy] = useState(searchParams.get('sort') || 'score_desc');
  const [page, setPage] = useState(Number(searchParams.get('page') || 1));

  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [highlights, setHighlights] = useState<ProductSummary[]>([]);
  const [recentlyViewed, setRecentlyViewed] = useState<any[]>([]);
  const [categories, setCategories] = useState<{ name: string; slug: string }[]>([]);
  const [catSpecSchemas, setCatSpecSchemas] = useState<any[]>([]);
  const [suggestions, setSuggestions] = useState<any[]>([]);
  const [parsedFilters, setParsedFilters] = useState<any>(null);
  const [mobileFilterOpen, setMobileFilterOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saveSearchMsg, setSaveSearchMsg] = useState('');

  const pageSize = 12;

  const syncUrlParams = (overrides: Record<string, string | null> = {}) => {
    const next = new URLSearchParams();
    const stateMap: Record<string, string> = {
      q: query,
      category: selectedCat,
      platform: platformFilter,
      max_price: maxPrice,
      min_rating: minRating,
      min_score: minScore,
      in_stock: inStockOnly ? 'true' : '',
      has_bank_offer: bankOfferOnly ? 'true' : '',
      recent_drop: recentDropOnly ? 'true' : '',
      verified_only: verifiedOnly ? 'true' : '',
      sort: sortBy,
      page: String(page),
      ...Object.fromEntries(Object.entries(overrides).map(([k, v]) => [k, v || ''])),
    };
    Object.entries(stateMap).forEach(([k, v]) => {
      if (v && !(k === 'page' && v === '1') && !(k === 'sort' && v === 'score_desc')) {
        next.set(k, v);
      }
    });
    setSearchParams(next, { replace: true });
  };

  const loadCatalog = async (targetPage = page) => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (selectedCat) params.set('category', selectedCat);
      if (platformFilter) params.set('platform', platformFilter);
      if (maxPrice) params.set('max_price', maxPrice);
      if (minRating) params.set('min_rating', minRating);
      if (minScore) params.set('min_score', minScore);
      if (inStockOnly) params.set('in_stock', 'true');
      if (bankOfferOnly) params.set('has_bank_offer', 'true');
      if (recentDropOnly) params.set('recent_drop', 'true');
      if (verifiedOnly) params.set('verified_only', 'true');
      if (query.trim()) params.set('q', query.trim());
      if (Object.keys(specFilters).length > 0) params.set('spec_filters', JSON.stringify(specFilters));
      params.set('sort_by', sortBy);
      params.set('page', String(targetPage));
      params.set('limit', String(pageSize));

      const res = await apiFetch<{ items: ProductSummary[]; total: number }>(`/products?${params.toString()}`);
      setProducts(res.items);
      setTotal(res.total);
      if (!selectedCat && !query.trim() && highlights.length === 0) {
        setHighlights(res.items.filter((x) => x.verdict === 'BUY NOW').slice(0, 4));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    apiFetch<{ name: string; slug: string }[]>('/categories').then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    if (selectedCat) {
      apiFetch<{ spec_filters: any[] }>(`/categories/${selectedCat}/filters`)
        .then((r) => setCatSpecSchemas(r.spec_filters || []))
        .catch(() => setCatSpecSchemas([]));
    } else {
      setCatSpecSchemas([]);
    }
  }, [selectedCat]);

  useEffect(() => {
    if (user) {
      apiFetch<{ items: any[] }>('/users/recently-viewed').then((r) => setRecentlyViewed(r.items)).catch(() => {});
    } else {
      setRecentlyViewed([]);
    }
  }, [user]);

  useEffect(() => {
    syncUrlParams();
    if (!query.trim()) {
      setParsedFilters(null);
      loadCatalog(page);
    } else {
      handleNaturalSearch(query);
    }
  }, [selectedCat, platformFilter, maxPrice, minRating, minScore, inStockOnly, bankOfferOnly, recentDropOnly, verifiedOnly, specFilters, sortBy, page]);

  useEffect(() => {
    const qParam = searchParams.get('q') || '';
    if (qParam && qParam !== query) {
      setQuery(qParam);
      handleNaturalSearch(qParam);
    }
  }, [searchParams.get('q')]);

  const handleNaturalSearch = async (qText = query) => {
    if (!qText.trim()) {
      setParsedFilters(null);
      loadCatalog(1);
      return;
    }
    setLoading(true);
    setSuggestions([]);
    try {
      const res = await apiFetch<{ results: ProductSummary[]; meta: any }>('/search/natural-language', {
        method: 'POST',
        body: JSON.stringify({
          query: qText,
          category: selectedCat || undefined,
          max_price: maxPrice ? Number(maxPrice) : undefined,
        }),
      });
      setProducts(res.results);
      setTotal(res.meta?.total_matches ?? res.results.length);
      setParsedFilters(res.meta);
    } finally {
      setLoading(false);
    }
  };

  const handleAutocomplete = async (val: string) => {
    setQuery(val);
    if (val.trim().length < 2) {
      setSuggestions([]);
      return;
    }
    try {
      const res = await apiFetch<{ suggestions: any[] }>(`/search/autocomplete?q=${encodeURIComponent(val.trim())}`);
      setSuggestions(res.suggestions || []);
    } catch {
      setSuggestions([]);
    }
  };

  const clearAllFilters = () => {
    setQuery('');
    setSelectedCat('');
    setPlatformFilter('');
    setMaxPrice('');
    setMinRating('');
    setMinScore('');
    setInStockOnly(false);
    setBankOfferOnly(false);
    setRecentDropOnly(false);
    setVerifiedOnly(false);
    setSpecFilters({});
    setParsedFilters(null);
    setPage(1);
    setSearchParams(new URLSearchParams(), { replace: true });
  };

  const saveCurrentSearch = async () => {
    if (!user) return setSaveSearchMsg('Sign in to save searches.');
    const label = query.trim() || selectedCat || 'Custom SmartBuy Filter';
    await apiFetch('/searches/saved', {
      method: 'POST',
      body: JSON.stringify({
        name: label,
        query_text: query.trim() || '*',
        filters_json: { category: selectedCat, maxPrice, platformFilter, specFilters },
      }),
    });
    setSaveSearchMsg('Search saved!');
  };

  const verdictBadge = (v?: string) => {
    if (v === 'BUY NOW') return 'bg-emerald-600 text-white';
    if (v === 'WAIT') return 'bg-amber-500 text-slate-950';
    return 'bg-blue-600 text-white';
  };

  const activeChips: { label: string; clear: () => void }[] = [];
  if (selectedCat) activeChips.push({ label: `Category: ${selectedCat}`, clear: () => { setSelectedCat(''); setSpecFilters({}); } });
  if (platformFilter) activeChips.push({ label: `Platform: ${platformFilter}`, clear: () => setPlatformFilter('') });
  if (maxPrice) activeChips.push({ label: `Max ${formatINR(Number(maxPrice))}`, clear: () => setMaxPrice('') });
  if (minRating) activeChips.push({ label: `Rating ≥ ${minRating}★`, clear: () => setMinRating('') });
  if (minScore) activeChips.push({ label: `SmartBuy ≥ ${minScore}`, clear: () => setMinScore('') });
  if (verifiedOnly) activeChips.push({ label: 'Verified Data Only', clear: () => setVerifiedOnly(false) });
  if (bankOfferOnly) activeChips.push({ label: 'Bank Offer Available', clear: () => setBankOfferOnly(false) });
  if (recentDropOnly) activeChips.push({ label: 'Price Drop', clear: () => setRecentDropOnly(false) });
  Object.entries(specFilters).forEach(([k, v]) => {
    if (v) activeChips.push({ label: `${k}: ${v}`, clear: () => setSpecFilters((prev) => { const n = { ...prev }; delete n[k]; return n; }) });
  });

  const renderFilterSidebar = () => (
    <div className="space-y-5 text-xs">
      <div className="flex items-center justify-between">
        <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
          <SlidersHorizontal className="h-4 w-4 text-blue-600" /> {t(language, 'filters')}
        </h2>
        <button onClick={clearAllFilters} className="font-semibold text-blue-600 hover:underline">
          {t(language, 'clearAll')}
        </button>
      </div>

      {/* Category Select */}
      <div>
        <label className="mb-1 block font-semibold text-slate-700">Category</label>
        <select
          value={selectedCat}
          onChange={(e) => {
            setSelectedCat(e.target.value);
            setSpecFilters({});
            setPage(1);
          }}
          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900"
        >
          <option value="">All Categories ({categories.length})</option>
          {categories.map((c) => (
            <option key={c.slug} value={c.slug}>{c.name}</option>
          ))}
        </select>
      </div>

      {/* Price Budget */}
      <div>
        <label className="mb-1 block font-semibold text-slate-700">Max Budget (₹ INR)</label>
        <input
          type="number"
          value={maxPrice}
          onChange={(e) => { setMaxPrice(e.target.value); setPage(1); }}
          placeholder="e.g. 50000"
          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900"
        />
        <div className="mt-2 flex flex-wrap gap-1.5">
          {[15000, 30000, 80000].map((amt) => (
            <button key={amt} onClick={() => { setMaxPrice(String(amt)); setPage(1); }} className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] hover:border-blue-500">
              ≤ {formatINR(amt)}
            </button>
          ))}
        </div>
      </div>

      {/* Platform */}
      <div>
        <label className="mb-1 block font-semibold text-slate-700">Platform</label>
        <select value={platformFilter} onChange={(e) => { setPlatformFilter(e.target.value); setPage(1); }} className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900">
          <option value="">All Platforms</option>
          <option value="amazon_in">Amazon India</option>
          <option value="flipkart">Flipkart</option>
          <option value="croma">Croma</option>
          <option value="reliance_digital">Reliance Digital</option>
          <option value="tata_cliq">Tata CLiQ</option>
          <option value="myntra">Myntra</option>
        </select>
      </div>

      {/* Rating & SmartBuy Score */}
      <div className="grid grid-cols-2 gap-2">
        <div>
          <label className="mb-1 block font-semibold text-slate-700">Min Rating</label>
          <select value={minRating} onChange={(e) => { setMinRating(e.target.value); setPage(1); }} className="w-full rounded-xl border border-slate-300 bg-white px-2 py-1.5 text-slate-900">
            <option value="">Any</option>
            <option value="4.0">4.0 ★+</option>
            <option value="4.3">4.3 ★+</option>
            <option value="4.5">4.5 ★+</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block font-semibold text-slate-700">Score ≥</label>
          <select value={minScore} onChange={(e) => { setMinScore(e.target.value); setPage(1); }} className="w-full rounded-xl border border-slate-300 bg-white px-2 py-1.5 text-slate-900">
            <option value="">Any</option>
            <option value="70">70+</option>
            <option value="80">80+</option>
            <option value="85">85+</option>
          </select>
        </div>
      </div>

      {/* Universal Boolean Toggles */}
      <div className="space-y-2 border-t border-slate-100 pt-3">
        <label className="flex items-center gap-2 text-slate-700"><input type="checkbox" checked={inStockOnly} onChange={(e) => setInStockOnly(e.target.checked)} /> In Stock Only</label>
        <label className="flex items-center gap-2 text-slate-700"><input type="checkbox" checked={bankOfferOnly} onChange={(e) => setBankOfferOnly(e.target.checked)} /> Bank Offers Available</label>
        <label className="flex items-center gap-2 text-slate-700"><input type="checkbox" checked={recentDropOnly} onChange={(e) => setRecentDropOnly(e.target.checked)} /> Recent Price Drop (&gt;3%)</label>
        <label className="flex items-center gap-2 text-slate-700"><input type="checkbox" checked={verifiedOnly} onChange={(e) => setVerifiedOnly(e.target.checked)} /> Verified Data Only (Hide Demo)</label>
      </div>

      {/* Schema-Driven Category Filters */}
      {catSpecSchemas.length > 0 && (
        <div className="space-y-3 border-t border-slate-200 pt-3">
          <div className="font-bold uppercase tracking-wider text-blue-700">{selectedCat} Specs</div>
          {catSpecSchemas.map((schema) => (
            <div key={schema.field_key}>
              <label className="mb-1 block font-semibold text-slate-700">{schema.label}</label>
              <select
                value={specFilters[schema.field_key] || ''}
                onChange={(e) => {
                  const val = e.target.value;
                  setSpecFilters((prev) => {
                    const next = { ...prev };
                    if (val) next[schema.field_key] = val;
                    else delete next[schema.field_key];
                    return next;
                  });
                  setPage(1);
                }}
                className="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-slate-900"
              >
                <option value="">Any {schema.label}</option>
                {schema.options?.map((opt: string) => (
                  <option key={opt} value={opt}>{opt}</option>
                ))}
              </select>
            </div>
          ))}
        </div>
      )}
    </div>
  );

  return (
    <div>
      {/* Navy Hero Foundation */}
      <section className="bg-slate-900 text-white">
        <div className="mx-auto max-w-7xl px-4 py-10">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-blue-400/30 bg-blue-500/15 px-3.5 py-1 text-xs font-medium text-blue-200">
              <Sparkles className="h-3.5 w-3.5 text-violet-300" />
              Version 2.0 • 12 Indian Languages • Camera Scan & Voice Commands • INR (₹)
            </div>
            <h1 className="text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
              {t(language, 'tagline')}
            </h1>
            <p className="mt-2.5 text-sm text-slate-300">
              Search by text, Hinglish/Telugu/Hindi transliterations, voice command, or point your camera to get verified cross-platform prices, Buy/Wait verdicts, and support channels.
            </p>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleNaturalSearch();
              }}
              className="relative mt-6 flex flex-col gap-2 sm:flex-row"
            >
              <div className="relative flex-1">
                <Search className="absolute left-3.5 top-3.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => handleAutocomplete(e.target.value)}
                  placeholder={t(language, 'searchPlaceholder')}
                  className="w-full rounded-xl border border-slate-700 bg-white py-3 pl-10 pr-20 text-sm text-slate-900 placeholder-slate-500 shadow-sm focus:border-blue-500 focus:outline-none"
                />
                <div className="absolute right-2.5 top-2 flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => setVoiceOpen(true)}
                    aria-label="Voice Search"
                    title="Voice Command"
                    className="rounded-lg p-1.5 text-slate-500 hover:bg-blue-50 hover:text-blue-600"
                  >
                    <Mic className="h-4 w-4" />
                  </button>
                  <Link
                    to="/scan"
                    aria-label="Camera Product Scan"
                    title="Camera Object Check"
                    className="rounded-lg p-1.5 text-slate-500 hover:bg-violet-50 hover:text-violet-600"
                  >
                    <Camera className="h-4 w-4" />
                  </Link>
                </div>

                {/* Autocomplete Suggestions */}
                {suggestions.length > 0 && (
                  <div className="absolute left-0 right-0 top-full z-30 mt-1 rounded-xl border border-slate-200 bg-white py-1 text-left text-xs text-slate-900 shadow-lg">
                    {suggestions.map((s, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => {
                          setQuery(s.label);
                          handleNaturalSearch(s.label);
                        }}
                        className="flex w-full items-center justify-between px-4 py-2 hover:bg-slate-50"
                      >
                        <span className="font-medium">{s.label}</span>
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] uppercase text-slate-500">{s.type}</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
              <button
                type="submit"
                className="rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-6 py-3 text-sm font-semibold text-white shadow-sm hover:opacity-95"
              >
                {t(language, 'searchBtn')}
              </button>
            </form>

            <div className="mt-4 flex flex-wrap justify-center gap-2">
              {EXAMPLE_QUERIES.map((eq) => (
                <button
                  key={eq}
                  onClick={() => {
                    setQuery(eq);
                    handleNaturalSearch(eq);
                  }}
                  className="rounded-full border border-slate-700 bg-slate-800/80 px-3 py-1 text-xs text-slate-200 hover:border-blue-400 hover:text-white"
                >
                  {eq}
                </button>
              ))}
            </div>

            {parsedFilters?.effective_filters && (
              <div className="mt-4 inline-flex flex-wrap items-center gap-2 rounded-lg border border-blue-400/30 bg-blue-950/60 px-3 py-1.5 text-xs text-blue-100">
                <span>AI Interpreted Filters:</span>
                {parsedFilters.effective_filters.category && (
                  <span className="rounded bg-blue-600/40 px-2 py-0.5">Category: {parsedFilters.effective_filters.category}</span>
                )}
                {parsedFilters.effective_filters.brand && (
                  <span className="rounded bg-blue-600/40 px-2 py-0.5">Brand: {parsedFilters.effective_filters.brand}</span>
                )}
                {parsedFilters.effective_filters.max_price && (
                  <span className="rounded bg-violet-600/40 px-2 py-0.5">Max: {formatINR(parsedFilters.effective_filters.max_price)}</span>
                )}
                <button onClick={() => setParsedFilters(null)} className="text-slate-300 hover:text-white"><X className="h-3.5 w-3.5" /></button>
              </div>
            )}
          </div>

          {/* V2 Quick Module Navigation Strip */}
          <div className="mt-8 grid grid-cols-2 gap-2.5 sm:grid-cols-4 lg:grid-cols-8">
            {[
              { to: '/scan', label: t(language, 'scan'), icon: Camera },
              { to: '/assistant', label: t(language, 'assistant'), icon: Bot },
              { to: '/support', label: t(language, 'support'), icon: Headphones },
              { to: '/compare', label: t(language, 'compare'), icon: GitCompare },
              { to: '/videos', label: t(language, 'videos'), icon: PlayCircle },
              { to: '/budget', label: t(language, 'budget'), icon: Calculator },
              { to: '/events', label: t(language, 'events'), icon: Calendar },
              { to: '/legal', label: t(language, 'legal'), icon: Award },
            ].map(({ to, label, icon: Icon }) => (
              <Link key={to} to={to} className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-800/70 px-3 py-2.5 text-xs font-medium text-slate-200 transition hover:border-blue-500 hover:bg-slate-800">
                <Icon className="h-4 w-4 shrink-0 text-blue-400" />
                <span className="truncate">{label}</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-4 py-8">
        {/* Price-Drop Highlights */}
        {highlights.length > 0 && (
          <section className="mb-8">
            <div className="mb-3 flex items-center gap-2">
              <TrendingDown className="h-4 w-4 text-emerald-600" />
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700">Verified Price-Drop & Buy-Now Highlights</h2>
            </div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {highlights.map((h) => (
                <Link key={h.id} to={`/products/${h.id}`} className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3 shadow-xs transition hover:border-blue-500">
                  <img src={h.image_url} alt={h.name} className="h-14 w-14 rounded-lg object-cover" />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-xs font-bold text-slate-900">{h.name}</div>
                    <div className="text-sm font-extrabold text-blue-700">{formatINR(h.lowest_price)}</div>
                    <div className="flex items-center gap-1.5 text-[10px] font-semibold text-emerald-700">
                      <Flame className="h-3 w-3" /> {h.verdict} • {h.smartbuy_score}/100
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}

        {/* Filter Sidebar + Product Grid */}
        <div className="grid gap-6 lg:grid-cols-4">
          {/* Desktop Sidebar */}
          <aside className="hidden rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:block">
            {renderFilterSidebar()}
          </aside>

          {/* Main Catalog Column */}
          <div className="space-y-5 lg:col-span-3">
            {/* Toolbar: Mobile Filter Button + Active Chips + Save Search + Sort */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => setMobileFilterOpen((v) => !v)}
                  className="flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 lg:hidden"
                >
                  <SlidersHorizontal className="h-3.5 w-3.5" /> {t(language, 'filters')}
                </button>
                <span className="text-xs font-semibold text-slate-600">{total} product(s)</span>
                {activeChips.map((ch) => (
                  <button
                    key={ch.label}
                    onClick={ch.clear}
                    className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-blue-800 hover:bg-blue-100"
                  >
                    {ch.label} <X className="h-3 w-3" />
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={saveCurrentSearch}
                  className="flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:border-blue-500"
                >
                  <BookmarkPlus className="h-3.5 w-3.5 text-blue-600" /> Save Search
                </button>
                <select
                  aria-label="Sort Products"
                  value={sortBy}
                  onChange={(e) => { setSortBy(e.target.value); setPage(1); }}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800"
                >
                  <option value="score_desc">SmartBuy Score</option>
                  <option value="price_asc">Price: Low to High</option>
                  <option value="price_desc">Price: High to Low</option>
                  <option value="rating_desc">Highest Rating</option>
                  <option value="biggest_drop">Biggest Price Drop</option>
                  <option value="best_value">Best Value</option>
                  <option value="newest">Newest</option>
                </select>
              </div>
            </div>

            {saveSearchMsg && <div className="text-xs font-medium text-emerald-700">{saveSearchMsg}</div>}

            {mobileFilterOpen && (
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-md lg:hidden">
                {renderFilterSidebar()}
              </div>
            )}

            {loading ? (
              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                {[1, 2, 3, 4, 5, 6].map((n) => (
                  <div key={n} className="h-72 animate-pulse rounded-2xl border border-slate-200 bg-white" />
                ))}
              </div>
            ) : products.length === 0 ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center">
                <p className="font-semibold text-slate-700">No products matched all selected filters.</p>
                <button onClick={clearAllFilters} className="mt-3 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white">
                  Reset All Filters
                </button>
              </div>
            ) : (
              <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                {products.map((p) => (
                  <Link
                    key={p.id}
                    to={`/products/${p.id}`}
                    className="group flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs transition hover:-translate-y-0.5 hover:border-blue-500 hover:shadow-md"
                  >
                    <div className="relative h-44 w-full overflow-hidden bg-slate-100">
                      <img src={p.image_url} alt={p.name} className="h-full w-full object-cover transition duration-300 group-hover:scale-105" />
                      <span className="absolute left-2.5 top-2.5 rounded-full bg-slate-900/85 px-2.5 py-0.5 text-[10px] font-bold text-white">
                        {p.data_status || 'DEMO DATA'}
                      </span>
                      {p.verdict && (
                        <span className={`absolute right-2.5 top-2.5 rounded-full px-2.5 py-0.5 text-[10px] font-bold shadow-xs ${verdictBadge(p.verdict)}`}>
                          {p.verdict}
                        </span>
                      )}
                    </div>
                    <div className="flex flex-1 flex-col justify-between p-4">
                      <div>
                        <div className="flex items-center justify-between text-[11px] font-semibold text-blue-700">
                          <span>{p.brand} • {p.category}</span>
                          {p.smartbuy_score !== undefined && (
                            <span className="flex items-center gap-0.5 text-violet-700">
                              <Award className="h-3 w-3" /> {p.smartbuy_score}/100
                            </span>
                          )}
                        </div>
                        <h3 className="mt-1 line-clamp-2 text-sm font-bold text-slate-900 group-hover:text-blue-700">{p.name}</h3>
                        <p className="mt-1 line-clamp-2 text-xs text-slate-500">{p.short_description}</p>
                      </div>
                      <div className="mt-4 flex items-end justify-between border-t border-slate-100 pt-3">
                        <div>
                          <div className="text-[10px] text-slate-500">Lowest on {p.best_platform || 'Multiple'}</div>
                          <div className="flex items-baseline gap-1.5">
                            <span className="text-lg font-extrabold text-slate-900">{formatINR(p.lowest_price)}</span>
                            {p.mrp && p.mrp > p.lowest_price && (
                              <span className="text-[11px] text-slate-400 line-through">{formatINR(p.mrp)}</span>
                            )}
                          </div>
                        </div>
                        <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700 group-hover:bg-blue-600 group-hover:text-white">
                          Analyze →
                        </span>
                      </div>
                    </div>
                  </Link>
                ))}
              </div>
            )}

            {/* Pagination */}
            {total > pageSize && (
              <div className="flex items-center justify-center gap-3 pt-2 text-xs">
                <button
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-semibold disabled:opacity-40"
                >
                  <ChevronLeft className="h-3.5 w-3.5" /> Prev
                </button>
                <span className="font-semibold text-slate-700">Page {page} of {Math.ceil(total / pageSize)}</span>
                <button
                  disabled={page >= Math.ceil(total / pageSize)}
                  onClick={() => setPage((p) => p + 1)}
                  className="flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-semibold disabled:opacity-40"
                >
                  Next <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Recently Viewed */}
        {recentlyViewed.length > 0 && (
          <section className="mt-10 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="mb-3 text-sm font-bold text-slate-900">Recently Viewed Products</h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {recentlyViewed.slice(0, 4).map((rv) => (
                <Link key={rv.id} to={`/products/${rv.id}`} className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-2.5 text-xs hover:border-blue-500">
                  <img src={rv.image_url} alt={rv.name} className="h-12 w-12 rounded-lg object-cover" />
                  <div className="min-w-0 flex-1">
                    <div className="truncate font-bold text-slate-900">{rv.name}</div>
                    <div className="font-semibold text-blue-700">{formatINR(rv.lowest_price)}</div>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
};
