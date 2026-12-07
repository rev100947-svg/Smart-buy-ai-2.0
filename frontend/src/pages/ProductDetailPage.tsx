import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import {
  AlertTriangle,
  Bell,
  Bookmark,
  Bot,
  CheckCircle2,
  ExternalLink,
  Flag,
  Headphones,
  Languages,
  PlayCircle,
  Send,
  Share2,
  ShieldCheck,
  Sparkles,
  ThumbsUp,
} from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { formatINR } from '../utils/i18n';

type ProductTab = 'overview' | 'specs' | 'prices' | 'history' | 'reviews' | 'videos' | 'offers' | 'support' | 'qa';

export const ProductDetailPage: React.FC = () => {
  const { id } = useParams();
  const { user, language, aiMode, setActiveProductId } = useAuth();
  const [data, setData] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<ProductTab>('overview');
  const [profile, setProfile] = useState('balanced');
  const [historyDays, setHistoryDays] = useState<number>(90);
  const [selectedCards, setSelectedCards] = useState<string[]>(['HDFC', 'SBI']);
  const [hasExchange, setHasExchange] = useState(false);
  const [exchangeVal, setExchangeVal] = useState(5000);
  const [stackResult, setStackResult] = useState<any>(null);
  const [alertType, setAlertType] = useState<'below_target' | 'percentage_drop'>('below_target');
  const [alertPrice, setAlertPrice] = useState('');
  const [dropPct, setDropPct] = useState('10');
  const [actionMsg, setActionMsg] = useState('');

  // V2 Hub states
  const [whereToBuy, setWhereToBuy] = useState<any>(null);
  const [reviewsHub, setReviewsHub] = useState<any>(null);
  const [reviewSummary, setReviewSummary] = useState<any>(null);
  const [reviewSourceFilter, setReviewSourceFilter] = useState('');
  const [newRevRating, setNewRevRating] = useState(5);
  const [newRevTitle, setNewRevTitle] = useState('');
  const [newRevBody, setNewRevBody] = useState('');
  const [videosData, setVideosData] = useState<any>(null);
  const [videoTab, setVideoTab] = useState('');
  const [supportData, setSupportData] = useState<any>(null);
  const [translatedDesc, setTranslatedDesc] = useState<any>(null);
  const [qaInput, setQaInput] = useState('');
  const [qaReply, setQaReply] = useState<any>(null);
  const [tcoYears, setTcoYears] = useState(3);
  const [tcoResult, setTcoResult] = useState<any>(null);

  const loadDetail = async (prof = profile) => {
    const res = await apiFetch(`/products/${id}?profile=${prof}`);
    setData(res);
    setTcoResult(res.total_cost_of_ownership);
    if (res.listings?.length > 0) {
      setAlertPrice(String(Math.round(res.listings[0].current_price * 0.92)));
      apiFetch('/offers/stack', {
        method: 'POST',
        body: JSON.stringify({
          listing_id: res.listings[0].listing_id,
          user_cards: selectedCards,
          memberships: [],
          has_exchange: hasExchange,
          exchange_value: hasExchange ? exchangeVal : 0,
        }),
      }).then(setStackResult).catch(() => {});
    }
    apiFetch(`/support/${res.product.brand.toLowerCase()}`).then(setSupportData).catch(() => {});
  };

  const loadReviews = () => {
    const qs = reviewSourceFilter ? `?source_type=${reviewSourceFilter}` : '';
    apiFetch(`/products/${id}/reviews${qs}`).then(setReviewsHub).catch(() => {});
    apiFetch(`/products/${id}/review-summary`).then(setReviewSummary).catch(() => {});
  };

  useEffect(() => {
    setActiveProductId(Number(id));
    loadDetail();
    apiFetch(`/products/${id}/where-to-buy`).then(setWhereToBuy).catch(() => {});
    loadReviews();
    apiFetch(`/products/${id}/videos?language=${language}`).then(setVideosData).catch(() => {});
    apiFetch(`/products/${id}/view`, { method: 'POST' }).catch(() => {});
    return () => setActiveProductId(null);
  }, [id, profile]);

  useEffect(() => {
    loadReviews();
  }, [reviewSourceFilter]);

  useEffect(() => {
    const qs = videoTab ? `?tab=${videoTab}&language=${language}` : `?language=${language}`;
    apiFetch(`/products/${id}/videos${qs}`).then(setVideosData).catch(() => {});
  }, [videoTab, language]);

  const recalcStack = async (listingId: number, cards = selectedCards, exch = hasExchange, exVal = exchangeVal) => {
    const st = await apiFetch('/offers/stack', {
      method: 'POST',
      body: JSON.stringify({ listing_id: listingId, user_cards: cards, memberships: [], has_exchange: exch, exchange_value: exch ? exVal : 0 }),
    });
    setStackResult(st);
  };

  const toggleCard = (bank: string) => {
    const next = selectedCards.includes(bank) ? selectedCards.filter((c) => c !== bank) : [...selectedCards, bank];
    setSelectedCards(next);
    if (data?.listings?.[0]) recalcStack(data.listings[0].listing_id, next);
  };

  const handleReportIncorrect = async (entityType: string, entityId: string) => {
    await apiFetch('/data-reports', {
      method: 'POST',
      body: JSON.stringify({ entity_type: entityType, entity_id: entityId, product_id: Number(id), reason: 'User flagged incorrect data for verification' }),
    });
    setActionMsg(`Reported ${entityType} record for moderator verification.`);
  };

  const handleTranslate = async () => {
    if (!data) return;
    const res = await apiFetch('/translate', {
      method: 'POST',
      body: JSON.stringify({
        text: data.product.short_description,
        target_language: language,
        entity_type: 'product',
        entity_id: String(data.product.id),
        field_name: 'short_description',
      }),
    });
    setTranslatedDesc(res);
  };

  const handleSubmitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return setActionMsg('Please sign in to post a SmartBuy review.');
    await apiFetch(`/products/${id}/reviews`, {
      method: 'POST',
      body: JSON.stringify({ rating: newRevRating, title: newRevTitle, body: newRevBody, language }),
    });
    setNewRevTitle('');
    setNewRevBody('');
    loadReviews();
    setActionMsg('Your SmartBuy review has been published!');
  };

  const handleQaSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qaInput.trim()) return;
    const res = await apiFetch('/ai/chat', {
      method: 'POST',
      body: JSON.stringify({ message: qaInput, mode: aiMode, language, product_id: Number(id) }),
    });
    setQaReply(res);
  };

  if (!data) {
    return <div className="mx-auto max-w-7xl px-4 py-12 text-center text-slate-500">Loading SmartBuy V2 product intelligence...</div>;
  }

  const { product, listings, price_history, buy_or_wait, forecast, deal_authenticity, smartbuy_score, purchase_regret_risk, alternatives } = data;
  const bestListing = listings?.[0];
  const filteredHistory = price_history ? price_history.slice(-Math.max(4, Math.ceil(historyDays / 2))) : [];

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8">
      {/* Top Hero + Sticky Decision Summary */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <img src={product.image_url} alt={product.name} className="h-64 w-full rounded-xl object-cover" />
          <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500">
            <span>Image: {product.image_source}</span>
            {product.gtin && <span>GTIN: {product.gtin}</span>}
          </div>
          {product.variants?.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {product.variants.map((v: any) => (
                <span key={v.id} className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700">{v.name}</span>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-semibold text-blue-700">{product.brand} • {product.category} • Model: {product.model_number}</span>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                {bestListing?.data_status || 'DEMO DATA'} • {bestListing ? new Date(bestListing.last_checked_at).toLocaleDateString() : 'Today'}
              </span>
              <button
                onClick={() => {
                  navigator.clipboard?.writeText(window.location.href);
                  setActionMsg('Product link copied!');
                }}
                className="inline-flex items-center gap-1 rounded-full border border-slate-200 px-2.5 py-0.5 text-[11px] font-medium text-slate-600 hover:border-blue-500"
              >
                <Share2 className="h-3 w-3" /> Share
              </button>
            </div>
          </div>

          <h1 className="text-2xl font-bold text-slate-900">{product.name}</h1>

          <div className="space-y-2">
            <p className="text-sm text-slate-600">{translatedDesc ? translatedDesc.translated_text : product.short_description}</p>
            <div className="flex flex-wrap items-center gap-2">
              {language !== 'en' && (
                <button onClick={handleTranslate} className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-blue-700">
                  <Languages className="h-3.5 w-3.5" /> Translate to {language.toUpperCase()}
                </button>
              )}
              {translatedDesc && (
                <button onClick={() => setTranslatedDesc(null)} className="text-[11px] font-medium text-slate-500 underline">
                  Show Original English ({translatedDesc.notice})
                </button>
              )}
            </div>
          </div>

          {/* Sticky Decision KPI Cards */}
          <div className="grid gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] text-slate-500">Lowest Price</div>
              <div className="text-xl font-extrabold text-slate-900">{formatINR(bestListing?.current_price)}</div>
              <div className="text-[11px] font-medium text-blue-700">{bestListing?.platform_name}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] text-slate-500">Buy or Wait</div>
              <div className="text-lg font-extrabold text-emerald-700">{buy_or_wait.verdict}</div>
              <div className="text-[11px] text-slate-500">Conf: {Math.round((buy_or_wait.confidence || 0) * 100)}%</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] text-slate-500">SmartBuy Score</div>
              <div className="text-xl font-extrabold text-violet-700">{smartbuy_score.overall_score}/100</div>
              <div className="text-[11px] text-slate-500">{smartbuy_score.profile}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] text-slate-500">Deal Authenticity</div>
              <div className="text-xl font-extrabold text-amber-600">{deal_authenticity.authenticity_score}/100</div>
              <div className="text-[11px] text-slate-500">{deal_authenticity.label}</div>
            </div>
          </div>

          {/* Action Bar: Outbound Buy + Alert + Watchlist + Report */}
          <div className="flex flex-wrap items-center gap-2.5 border-t border-slate-100 pt-4 text-xs">
            {bestListing && (
              <a
                href={`/api/v1/outbound/${bestListing.listing_id}`}
                target="_blank"
                rel="noopener noreferrer sponsored"
                className="inline-flex items-center gap-1.5 rounded-lg bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 font-bold text-white shadow-xs hover:opacity-95"
              >
                Buy on {bestListing.platform_name} <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}
            <select value={alertType} onChange={(e) => setAlertType(e.target.value as any)} className="rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-slate-800">
              <option value="below_target">Target (₹)</option>
              <option value="percentage_drop">Drop (%)</option>
            </select>
            {alertType === 'below_target' ? (
              <input type="number" value={alertPrice} onChange={(e) => setAlertPrice(e.target.value)} className="w-28 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-slate-900" />
            ) : (
              <input type="number" value={dropPct} onChange={(e) => setDropPct(e.target.value)} className="w-20 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-slate-900" />
            )}
            <button
              onClick={async () => {
                if (!user) return setActionMsg('Please sign in to set alerts.');
                const body = alertType === 'percentage_drop'
                  ? { product_id: Number(id), condition_type: 'percentage_drop', drop_percentage: Number(dropPct), channels: ['in_app'] }
                  : { product_id: Number(id), condition_type: 'below_target', target_price: Number(alertPrice), channels: ['in_app'] };
                const res = await apiFetch('/alerts', { method: 'POST', body: JSON.stringify(body) });
                setActionMsg(`Alert active (target ${formatINR(res.target_price)}).`);
              }}
              className="flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-2 font-semibold text-white hover:bg-blue-700"
            >
              <Bell className="h-3.5 w-3.5" /> Alert
            </button>
            <button
              onClick={async () => {
                if (!user) return setActionMsg('Sign in to save to watchlist.');
                await apiFetch('/wishlist', { method: 'POST', body: JSON.stringify({ product_id: Number(id), target_price: Number(alertPrice) || undefined }) });
                setActionMsg('Added to watchlist!');
              }}
              className="flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 font-semibold text-slate-700 hover:border-blue-500"
            >
              <Bookmark className="h-3.5 w-3.5" /> Watchlist
            </button>
            <button onClick={() => handleReportIncorrect('price', String(bestListing?.listing_id || product.id))} className="inline-flex items-center gap-1 text-[11px] font-medium text-rose-600 hover:underline">
              <Flag className="h-3 w-3" /> Report Incorrect Data
            </button>
            {actionMsg && <span className="w-full text-xs font-semibold text-emerald-700">{actionMsg}</span>}
          </div>
        </div>
      </div>

      {/* 9-Tab Navigation Bar */}
      <div className="sticky top-14 z-30 flex flex-wrap gap-1.5 rounded-2xl border border-slate-200 bg-white p-2 shadow-xs" role="tablist">
        {([
          { id: 'overview', label: 'Overview' },
          { id: 'specs', label: 'Specs' },
          { id: 'prices', label: 'Prices (Where to Buy)' },
          { id: 'history', label: 'Price History' },
          { id: 'reviews', label: `Reviews (${reviewsHub?.total || 0})` },
          { id: 'videos', label: `Videos (${videosData?.videos?.length || 0})` },
          { id: 'offers', label: 'Offers Stacker' },
          { id: 'support', label: 'Customer Care' },
          { id: 'qa', label: 'AI Q&A' },
        ] as { id: ProductTab; label: string }[]).map((tb) => (
          <button
            key={tb.id}
            role="tab"
            aria-selected={activeTab === tb.id}
            onClick={() => setActiveTab(tb.id)}
            className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
              activeTab === tb.id ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
            }`}
          >
            {tb.label}
          </button>
        ))}
      </div>

      {/* TAB: OVERVIEW */}
      {activeTab === 'overview' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <h2 className="text-lg font-bold text-slate-900">AI Buy / Wait Intelligence</h2>
            <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 p-4">
              <div>
                <div className="text-xs text-slate-500">Current Timing Recommendation</div>
                <div className="text-2xl font-extrabold text-emerald-700">{buy_or_wait.verdict}</div>
              </div>
              {buy_or_wait.potential_savings_estimate_inr > 0 && (
                <div className="text-right text-xs">
                  <div className="text-slate-500">Est. Potential Wait Savings</div>
                  <div className="text-base font-bold text-amber-700">{formatINR(buy_or_wait.potential_savings_estimate_inr)}</div>
                </div>
              )}
            </div>
            <ul className="space-y-1.5 text-xs text-slate-700">
              {buy_or_wait.evidence?.map((ev: string, i: number) => (
                <li key={i} className="flex items-start gap-2"><CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />{ev}</li>
              ))}
            </ul>
            <p className="text-[11px] text-slate-500">{buy_or_wait.disclaimer}</p>
          </div>

          <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">SmartBuy Score Factor Breakdown</h2>
              <select value={profile} onChange={(e) => setProfile(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs">
                <option value="balanced">Balanced</option>
                <option value="budget">Budget Focus</option>
                <option value="performance">Performance</option>
                <option value="long_term_value">Long-Term Value</option>
              </select>
            </div>
            {Object.entries(smartbuy_score.factor_scores || {}).map(([k, val]: any) => (
              <div key={k} className="space-y-1">
                <div className="flex justify-between font-medium capitalize text-slate-700">
                  <span>{k.replace(/_/g, ' ')}</span>
                  <strong>{val}/100</strong>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                  <div className="h-full rounded-full bg-gradient-to-r from-blue-600 to-violet-600" style={{ width: `${val}%` }} />
                </div>
              </div>
            ))}
            {purchase_regret_risk && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-amber-900">
                <strong>Post-Purchase Regret Risk:</strong> {purchase_regret_risk.risk_level} ({purchase_regret_risk.risk_score}/100) —{' '}
                {purchase_regret_risk.risk_factors?.join(' ')}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB: SPECS & TCO */}
      {activeTab === 'specs' && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Verified Technical Specifications</h2>
              <button onClick={() => handleReportIncorrect('spec', String(product.id))} className="text-xs text-rose-600 hover:underline">Report Spec Error</button>
            </div>
            <div className="divide-y divide-slate-100 text-xs">
              {product.specifications?.map((s: any, idx: number) => (
                <div key={idx} className="flex justify-between py-2.5">
                  <span className="font-semibold text-slate-500">{s.group} • {s.key}</span>
                  <span className="font-bold text-slate-900">{s.value}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Total Cost of Ownership ({tcoYears} Yr)</h2>
              <select
                value={tcoYears}
                onChange={async (e) => {
                  const y = Number(e.target.value);
                  setTcoYears(y);
                  const res = await apiFetch('/ai/tco', { method: 'POST', body: JSON.stringify({ product_id: Number(id), ownership_years: y }) });
                  setTcoResult(res);
                }}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1"
              >
                <option value={2}>2 Years</option>
                <option value={3}>3 Years</option>
                <option value={5}>5 Years</option>
              </select>
            </div>
            {tcoResult && (
              <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="flex justify-between"><span>Purchase Price</span><strong>{formatINR(tcoResult.breakdown_inr.purchase_price)}</strong></div>
                <div className="flex justify-between"><span>Extended Warranty</span><span>{formatINR(tcoResult.breakdown_inr.extended_warranty)}</span></div>
                <div className="flex justify-between"><span>Maintenance</span><span>{formatINR(tcoResult.breakdown_inr.maintenance)}</span></div>
                <div className="flex justify-between"><span>Est. Electricity</span><span>{formatINR(tcoResult.breakdown_inr.electricity)}</span></div>
                <div className="flex justify-between text-emerald-700"><span>Est. Resale Credit</span><span>-{formatINR(tcoResult.breakdown_inr.estimated_resale_value)}</span></div>
                <div className="flex justify-between border-t border-slate-200 pt-2 text-sm font-extrabold text-slate-900">
                  <span>Net Ownership Cost</span><span>{formatINR(tcoResult.breakdown_inr.net_tco)}</span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB: WHERE TO BUY */}
      {activeTab === 'prices' && (
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Buy on Any Platform (Where to Buy Hub)</h2>
              <p className="text-xs font-medium text-blue-700">{whereToBuy?.price_match_summary}</p>
            </div>
            <span className="rounded-lg bg-slate-100 px-3 py-1.5 text-[11px] text-slate-600">{whereToBuy?.affiliate_disclosure}</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th className="py-2">Platform & Seller</th>
                  <th className="py-2">Total Payable</th>
                  <th className="py-2">Delivery & Return</th>
                  <th className="py-2">Status & Freshness</th>
                  <th className="py-2">Buy Link</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {whereToBuy?.listings?.map((l: any) => (
                  <tr key={l.listing_id} className="hover:bg-slate-50">
                    <td className="py-3">
                      <div className="flex items-center gap-2 font-bold text-slate-900">
                        {l.platform_name}
                        {l.is_best_price && <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] text-emerald-800">BEST PRICE</span>}
                      </div>
                      <div className="text-[11px] text-slate-500">{l.seller_name} ({l.seller_rating}★)</div>
                    </td>
                    <td className="py-3 font-extrabold text-slate-900">
                      {l.total_payable ? formatINR(l.total_payable) : <span className="text-amber-700">{l.price_status_note}</span>}
                    </td>
                    <td className="py-3 text-slate-600">{l.delivery_estimate} • {l.return_policy_days}d returns</td>
                    <td className="py-3">
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">{l.data_status}</span>
                      <div className="text-[10px] text-slate-400">{new Date(l.last_updated).toLocaleDateString()}</div>
                    </td>
                    <td className="py-3">
                      <a
                        href={l.outbound_url}
                        target="_blank"
                        rel="noopener noreferrer sponsored"
                        className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-1.5 font-semibold text-white hover:bg-blue-700"
                      >
                        Buy on {l.platform_name} <ExternalLink className="h-3 w-3" />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB: PRICE HISTORY */}
      {activeTab === 'history' && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Price History Trend ({historyDays} Days)</h2>
              <p className="text-xs text-slate-500">
                7d Avg: {formatINR(buy_or_wait.stats?.['7d']?.avg)} • 90d Avg: {formatINR(buy_or_wait.stats?.['90d']?.avg)} • 365d Min: {formatINR(buy_or_wait.stats?.['365d']?.min)}
              </p>
            </div>
            <div className="flex items-center gap-1.5">
              {[{ label: '7D', days: 7 }, { label: '30D', days: 30 }, { label: '90D', days: 90 }, { label: '6M', days: 180 }, { label: '1Y', days: 365 }].map((tf) => (
                <button
                  key={tf.label}
                  onClick={() => setHistoryDays(tf.days)}
                  className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold ${historyDays === tf.days ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700'}`}
                >
                  {tf.label}
                </button>
              ))}
            </div>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={filteredHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 11 }} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} domain={['auto', 'auto']} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', color: '#f8fafc', fontSize: '12px' }} />
                <Area type="monotone" dataKey="price" stroke="#2563eb" fill="#3b82f6" fillOpacity={0.18} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* TAB: UNIFIED REVIEWS HUB */}
      {activeTab === 'reviews' && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
            <h2 className="text-lg font-bold text-slate-900">Unified Review Summary</h2>
            <div className="rounded-xl bg-slate-900 p-4 text-white">
              <div className="text-slate-400">Weighted Combined Rating</div>
              <div className="text-3xl font-extrabold text-amber-400">{reviewsHub?.weighted_combined_rating || '—'} / 5.0</div>
              <div className="mt-1 text-[11px] text-slate-300">{reviewSummary?.evidence_statement}</div>
            </div>
            <p className="text-[11px] text-slate-500">{reviewsHub?.formula_note}</p>
            {reviewSummary?.suspicious_indicators?.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-amber-900">
                <strong className="flex items-center gap-1"><AlertTriangle className="h-3.5 w-3.5" /> Signal Needing Verification:</strong>
                {reviewSummary.suspicious_indicators.join(' ')}
              </div>
            )}
            <form onSubmit={handleSubmitReview} className="space-y-2 border-t border-slate-100 pt-3">
              <div className="font-bold text-slate-900">Write a SmartBuy User Review</div>
              <select value={newRevRating} onChange={(e) => setNewRevRating(Number(e.target.value))} className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5">
                <option value={5}>5 ★ Excellent</option>
                <option value={4}>4 ★ Good</option>
                <option value={3}>3 ★ Average</option>
                <option value={2}>2 ★ Poor</option>
                <option value={1}>1 ★ Issue</option>
              </select>
              <input required value={newRevTitle} onChange={(e) => setNewRevTitle(e.target.value)} placeholder="Review headline..." className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5" />
              <textarea required rows={3} value={newRevBody} onChange={(e) => setNewRevBody(e.target.value)} placeholder="Share real experience (pros, cons, battery, service)..." className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5" />
              <button type="submit" className="w-full rounded-xl bg-blue-600 py-2 font-semibold text-white hover:bg-blue-700">Publish Review</button>
            </form>
          </div>

          <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs lg:col-span-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-bold text-slate-900">All Sources ({reviewsHub?.total || 0})</h2>
              <div className="flex flex-wrap gap-1.5">
                {[
                  { id: '', label: 'All Sources' },
                  { id: 'platform', label: 'Platform' },
                  { id: 'smartbuy_user', label: 'SmartBuy Users' },
                  { id: 'editorial', label: 'Editorial' },
                ].map((f) => (
                  <button
                    key={f.id}
                    onClick={() => setReviewSourceFilter(f.id)}
                    className={`rounded-lg px-2.5 py-1 font-semibold ${reviewSourceFilter === f.id ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700'}`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
            </div>
            <div className="space-y-3">
              {reviewsHub?.reviews?.map((r: any) => (
                <div key={r.id} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-blue-100 px-2 py-0.5 text-[10px] font-bold uppercase text-blue-800">{r.source_type}</span>
                      <span className="font-bold text-slate-900">{r.title}</span>
                    </div>
                    <span className="font-bold text-amber-600">{r.rating} ★</span>
                  </div>
                  <p className="mt-1.5 text-slate-700">{r.body}</p>
                  <div className="mt-2 flex flex-wrap items-center justify-between text-[11px] text-slate-500">
                    <span>{r.author_alias} • {r.data_status} {r.verified_interest ? '• Verified Interest' : ''}</span>
                    <div className="flex items-center gap-3">
                      <button
                        onClick={async () => {
                          if (!user) return setActionMsg('Sign in to vote helpful.');
                          await apiFetch(`/reviews/${r.id}/vote`, { method: 'POST' });
                          loadReviews();
                        }}
                        className="inline-flex items-center gap-1 hover:text-blue-600"
                      >
                        <ThumbsUp className="h-3 w-3" /> Helpful ({r.helpful_votes})
                      </button>
                      <button
                        onClick={async () => {
                          await apiFetch(`/reviews/${r.id}/report`, { method: 'POST', body: JSON.stringify({ reason: 'Flagged by user' }) });
                          setActionMsg('Review reported to moderator queue.');
                        }}
                        className="text-rose-600 hover:underline"
                      >
                        Report
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB: VIDEOS */}
      {activeTab === 'videos' && (
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900"><PlayCircle className="h-5 w-5 text-blue-600" /> Product Video Hub</h2>
              <p className="text-[11px] text-slate-500">{videosData?.api_message}</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {[
                { id: '', label: 'All' },
                { id: 'expert_review', label: 'Expert Reviews' },
                { id: 'unboxing', label: 'Unboxings' },
                { id: 'comparison', label: 'Comparisons' },
                { id: 'long_term', label: 'Long-Term Use' },
                { id: 'buying_guide', label: 'Buying Guides' },
                { id: 'regional', label: 'Regional Language' },
              ].map((tItem) => (
                <button
                  key={tItem.id}
                  onClick={() => setVideoTab(tItem.id)}
                  className={`rounded-lg px-2.5 py-1 font-semibold ${videoTab === tItem.id ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700'}`}
                >
                  {tItem.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {videosData?.videos?.map((v: any) => (
              <div key={v.id} className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div>
                  <div className="flex items-center justify-between gap-1">
                    <span className="rounded bg-blue-100 px-2 py-0.5 text-[10px] font-bold uppercase text-blue-800">{v.video_type.replace('_', ' ')}</span>
                    <span className="text-[10px] font-semibold text-slate-500">{v.data_status}</span>
                  </div>
                  <h3 className="mt-2 font-bold text-slate-900">{v.title}</h3>
                  <div className="mt-1 text-slate-500">Creator: {v.creator} • Lang: {v.language.toUpperCase()} • {v.duration}</div>
                  {v.is_sponsored && <div className="mt-1 text-[10px] font-bold text-amber-700">Disclosure: Indicates Sponsored / Paid Promotion</div>}
                </div>
                <div className="mt-3 pt-2">
                  <a href={v.video_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 font-semibold text-white hover:bg-blue-600">
                    Open on YouTube <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB: OFFERS STACKER */}
      {activeTab === 'offers' && (
        <div className="max-w-xl rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
          <h2 className="text-lg font-bold text-slate-900">Smart Offer Stacker ({bestListing?.platform_name})</h2>
          <div className="mt-4 flex flex-wrap gap-2">
            {['HDFC', 'ICICI', 'SBI', 'AXIS'].map((bank) => (
              <button key={bank} onClick={() => toggleCard(bank)} className={`rounded-lg border px-3 py-1.5 font-semibold ${selectedCards.includes(bank) ? 'border-blue-600 bg-blue-50 text-blue-700' : 'border-slate-300 text-slate-600'}`}>
                {bank} Card
              </button>
            ))}
          </div>
          <div className="mt-3 flex items-center gap-2">
            <input
              type="checkbox"
              checked={hasExchange}
              onChange={(e) => {
                setHasExchange(e.target.checked);
                if (bestListing) recalcStack(bestListing.listing_id, selectedCards, e.target.checked, exchangeVal);
              }}
            />
            <span>Include Exchange Bonus:</span>
            <input type="number" value={exchangeVal} onChange={(e) => setExchangeVal(Number(e.target.value))} className="w-24 rounded border border-slate-300 bg-white px-2 py-1" />
          </div>
          {stackResult && (
            <div className="mt-4 space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="flex justify-between"><span>Base Selling Price</span><span>{formatINR(stackResult.original_price)}</span></div>
              <div className="flex justify-between"><span>Delivery & Fees</span><span>+{formatINR(stackResult.delivery_and_fees)}</span></div>
              <div className="flex justify-between font-bold text-emerald-700"><span>Eligible Savings</span><span>-{formatINR(stackResult.total_savings)}</span></div>
              <div className="flex justify-between border-t border-slate-200 pt-2 text-sm font-extrabold text-slate-900"><span>Final Payable</span><span>{formatINR(stackResult.final_payable_price)}</span></div>
              <div className="text-[11px] text-slate-500">{stackResult.explanation}</div>
            </div>
          )}
        </div>
      )}

      {/* TAB: SUPPORT */}
      {activeTab === 'support' && (
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900"><Headphones className="h-5 w-5 text-blue-600" /> {product.brand} Verified Customer Care & Warranty</h2>
            <Link to="/support" className="font-semibold text-blue-600 hover:underline">Open Full Support & Complaint Helper →</Link>
          </div>
          {supportData?.verified_contacts_found ? (
            <div className="grid gap-3 sm:grid-cols-2">
              {supportData.contacts?.map((c: any) => (
                <div key={c.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <div className="flex justify-between font-bold text-slate-900"><span>{c.channel_type.toUpperCase()}</span><span className="text-emerald-700">{c.data_status}</span></div>
                  <a href={c.value} target="_blank" rel="noreferrer" className="mt-1 inline-flex items-center gap-1 text-blue-700 hover:underline">{c.value} <ExternalLink className="h-3 w-3" /></a>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-slate-600">No direct brand contact stored locally — check official manufacturer portal or use <Link to="/support" className="text-blue-600 underline">National Consumer Helpline (1915)</Link>.</p>
          )}
        </div>
      )}

      {/* TAB: AI Q&A */}
      {activeTab === 'qa' && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900"><Bot className="h-5 w-5 text-violet-600" /> Ask SmartBuy AI About {product.name} ({aiMode} Mode)</h2>
          <form onSubmit={handleQaSubmit} className="mt-3 flex gap-2">
            <input value={qaInput} onChange={(e) => setQaInput(e.target.value)} placeholder="Ask: Should I buy this now or wait for Big Billion Days?" className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
            <button type="submit" className="flex items-center gap-1 rounded-xl bg-blue-600 px-4 py-2 font-semibold text-white"><Send className="h-3.5 w-3.5" /> Ask</button>
          </form>
          {qaReply && (
            <div className="mt-4 whitespace-pre-line rounded-xl border border-slate-200 bg-slate-50 p-4 leading-relaxed text-slate-800">
              {qaReply.reply}
            </div>
          )}
        </div>
      )}

      {/* Alternatives Strip */}
      {alternatives?.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="mb-3 text-base font-bold text-slate-900">Stronger / Cheaper Alternatives</h2>
          <div className="grid gap-4 sm:grid-cols-3">
            {alternatives.map((alt: any) => (
              <Link key={alt.id} to={`/products/${alt.id}`} className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3 hover:border-blue-500">
                <img src={alt.image_url} alt={alt.name} className="h-14 w-14 rounded-lg object-cover" />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-xs font-bold text-slate-900">{alt.name}</div>
                  <div className="text-xs font-extrabold text-blue-700">{formatINR(alt.lowest_price)}</div>
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
