import React, { useEffect, useState } from 'react';
import { ExternalLink, FileWarning, Headphones, LifeBuoy, MapPin, MessageSquarePlus, ShieldAlert } from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';

export const SupportAndFeedbackPage: React.FC = () => {
  const { language, user } = useAuth();
  const [directory, setDirectory] = useState<any>(null);
  const [search, setSearch] = useState('');
  const [issueType, setIssueType] = useState('defective');
  const [entityName, setEntityName] = useState('Amazon India');
  const [productName, setProductName] = useState('');
  const [orderId, setOrderId] = useState('');
  const [guided, setGuided] = useState<any>(null);

  const [fbType, setFbType] = useState('product_suggestion');
  const [fbRating, setFbRating] = useState(5);
  const [fbSubject, setFbSubject] = useState('');
  const [fbMsg, setFbMsg] = useState('');
  const [ticketCreated, setTicketCreated] = useState<string | null>(null);
  const [tickets, setTickets] = useState<any[]>([]);
  const [statusNotice, setStatusNotice] = useState('');

  const loadDirectory = (q = search) => {
    const qs = q.trim() ? `?search=${encodeURIComponent(q.trim())}` : '';
    apiFetch(`/support${qs}`).then(setDirectory).catch(() => {});
  };

  const loadTickets = () => {
    apiFetch<{ tickets: any[] }>('/feedback').then((r) => setTickets(r.tickets)).catch(() => {});
  };

  useEffect(() => {
    loadDirectory();
    loadTickets();
  }, [user]);

  const runGuidedHelp = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch('/support/guided-help', {
      method: 'POST',
      body: JSON.stringify({
        issue_type: issueType,
        brand_or_platform: entityName,
        product_name: productName || 'Product Item',
        order_id: orderId || '[ORDER-ID]',
        language,
      }),
    });
    setGuided(res);
  };

  const submitFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch<any>('/feedback', {
      method: 'POST',
      body: JSON.stringify({ feedback_type: fbType, rating: fbRating, subject: fbSubject, message: fbMsg }),
    });
    setTicketCreated(res.ticket_code);
    setFbSubject('');
    setFbMsg('');
    loadTickets();
  };

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8">
      {/* Header + NCH Escalation */}
      <div className="rounded-2xl bg-slate-900 p-6 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="flex items-center gap-2 text-2xl font-bold"><Headphones className="h-6 w-6 text-blue-400" /> Verified Customer Care & After-Sales Directory</h1>
            <p className="mt-1 text-xs text-slate-300">
              Every contact shows its official source URL & verification status. If direct phone/email is unverified, only official portals are shown.
            </p>
          </div>
          <div className="rounded-xl border border-amber-400/40 bg-amber-500/15 px-4 py-2.5 text-xs">
            <div className="font-bold text-amber-200">India National Consumer Helpline (Govt.)</div>
            <div className="text-slate-200">
              Toll-Free: <strong>1915</strong> •{' '}
              <a href="https://consumerhelpline.gov.in/" target="_blank" rel="noreferrer" className="underline hover:text-white">
                consumerhelpline.gov.in
              </a>
            </div>
          </div>
        </div>
      </div>

      {statusNotice && <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">{statusNotice}</div>}

      {/* Customer Care Directory */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-slate-900">Brand & Platform Support Channels</h2>
          <div className="flex gap-2">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter brand/platform (Amazon, Apple, Samsung...)"
              className="w-64 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900"
            />
            <button onClick={() => loadDirectory(search)} className="rounded-xl bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white">Filter</button>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {directory?.contacts?.map((c: any) => (
            <div key={c.id} className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-slate-900">{c.entity_name}</span>
                  <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">{c.data_status}</span>
                </div>
                <div className="mt-1 capitalize text-slate-500">{c.channel_type.replace('_', ' ')} • {c.working_hours || 'See official portal'}</div>
                <div className="mt-2 break-all font-medium text-blue-700">
                  {c.value.startsWith('http') ? (
                    <a href={c.value} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:underline">
                      Open Official Portal <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : (
                    c.value
                  )}
                </div>
              </div>
              <div className="mt-3 flex items-center justify-between border-t border-slate-200 pt-2 text-[10px] text-slate-500">
                <span>Verified: {new Date(c.last_verified_at).toLocaleDateString()}</span>
                <button
                  onClick={async () => {
                    await apiFetch(`/support/report-outdated?contact_id=${c.id}`, { method: 'POST' });
                    setStatusNotice(`Flagged ${c.entity_name} contact for admin re-verification.`);
                  }}
                  className="inline-flex items-center gap-1 text-rose-600 hover:underline"
                >
                  <FileWarning className="h-3 w-3" /> Report Outdated
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Authorized Service Centers + Guided Help Flow */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="mb-3 flex items-center gap-2 text-lg font-bold text-slate-900"><LifeBuoy className="h-5 w-5 text-violet-600" /> AI-Assisted Guided Support & Complaint Draft</h2>
          <form onSubmit={runGuidedHelp} className="grid gap-3 text-xs sm:grid-cols-2">
            <select value={issueType} onChange={(e) => setIssueType(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900">
              <option value="defective">My product is defective</option>
              <option value="wrong_item">Wrong item delivered</option>
              <option value="refund">I want a refund</option>
              <option value="warranty_claim">Brand warranty claim</option>
              <option value="delivery_delayed">Delivery delayed</option>
            </select>
            <input value={entityName} onChange={(e) => setEntityName(e.target.value)} placeholder="Platform / Brand" className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
            <input value={productName} onChange={(e) => setProductName(e.target.value)} placeholder="Product Name" className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
            <input value={orderId} onChange={(e) => setOrderId(e.target.value)} placeholder="Order ID (optional)" className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
            <button type="submit" className="rounded-xl bg-blue-600 py-2 font-semibold text-white hover:bg-blue-700 sm:col-span-2">
              Generate Steps & Complaint Email Draft
            </button>
          </form>

          {guided && (
            <div className="mt-4 space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
              <div className="font-bold text-slate-900">{guided.title}</div>
              <ol className="list-inside list-decimal space-y-1 text-slate-700">
                {guided.steps.map((s: string, i: number) => <li key={i}>{s}</li>)}
              </ol>
              <div className="text-[11px] font-semibold text-slate-600">Documents: {guided.documents_to_keep.join(' • ')}</div>
              <textarea readOnly rows={6} value={guided.complaint_email_draft} className="w-full rounded-lg border border-slate-300 bg-white p-2.5 font-mono text-[11px] text-slate-800" />
              <div className="text-[10px] text-slate-500">{guided.disclaimer}</div>
            </div>
          )}
        </div>

        {/* Service Centers + Platform Feedback */}
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900"><MapPin className="h-4 w-4 text-blue-600" /> Authorized Service Centre Locators</h2>
            <div className="space-y-2 text-xs">
              {directory?.service_centers?.map((sc: any) => (
                <div key={sc.id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <div>
                    <div className="font-bold text-slate-900">{sc.brand_name} — {sc.city}, {sc.state}</div>
                    <div className="text-[11px] text-slate-500">{sc.address}</div>
                  </div>
                  <a href={sc.locator_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 font-semibold text-blue-700 border border-slate-200 hover:border-blue-500">
                    Locate <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900"><MessageSquarePlus className="h-4 w-4 text-violet-600" /> Platform Feedback & Wrong Data Tickets</h2>
            <form onSubmit={submitFeedback} className="space-y-2.5 text-xs">
              <div className="grid gap-2 sm:grid-cols-2">
                <select value={fbType} onChange={(e) => setFbType(e.target.value)} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900">
                  <option value="product_suggestion">Suggest a Product</option>
                  <option value="wrong_price">Report Wrong Price</option>
                  <option value="wrong_match">Report Wrong Match</option>
                  <option value="bug">Report Bug</option>
                  <option value="rating">Rate SmartBuy AI</option>
                </select>
                <select value={fbRating} onChange={(e) => setFbRating(Number(e.target.value))} className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900">
                  <option value={5}>5 ★ Excellent</option>
                  <option value={4}>4 ★ Good</option>
                  <option value={3}>3 ★ Fair</option>
                  <option value={2}>2 ★ Needs Work</option>
                  <option value={1}>1 ★ Issue</option>
                </select>
              </div>
              <input required value={fbSubject} onChange={(e) => setFbSubject(e.target.value)} placeholder="Subject" className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
              <textarea required rows={2} value={fbMsg} onChange={(e) => setFbMsg(e.target.value)} placeholder="Describe feedback or issue..." className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
              <button type="submit" className="rounded-xl bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-blue-700">Submit Ticket</button>
            </form>
            {ticketCreated && <div className="mt-2 text-xs font-bold text-emerald-700">Ticket created: {ticketCreated} (Status: open)</div>}
            {tickets.length > 0 && (
              <div className="mt-3 space-y-1.5 border-t border-slate-100 pt-3 text-xs">
                <div className="font-semibold text-slate-500">Recent Feedback Tickets</div>
                {tickets.slice(0, 4).map((tk) => (
                  <div key={tk.ticket_code} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-1.5">
                    <span className="font-medium text-slate-800">{tk.ticket_code}: {tk.subject}</span>
                    <span className="rounded bg-blue-100 px-2 py-0.5 text-[10px] font-bold uppercase text-blue-800">{tk.status}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
