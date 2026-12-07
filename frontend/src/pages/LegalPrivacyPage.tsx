import React, { useEffect, useState } from 'react';
import { Download, Lock, ShieldCheck, Trash2 } from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';

export const LegalPrivacyPage: React.FC = () => {
  const { user } = useAuth();
  const [consents, setConsents] = useState({ camera: false, microphone: false, location: false, personalization: true });
  const [msg, setMsg] = useState('');

  useEffect(() => {
    apiFetch<any>('/privacy/consents')
      .then((res) => {
        if (res.consents) setConsents(res.consents);
      })
      .catch(() => {});
  }, [user]);

  const toggleConsent = async (key: keyof typeof consents) => {
    const nextVal = !consents[key];
    setConsents({ ...consents, [key]: nextVal });
    await apiFetch('/privacy/consents', {
      method: 'POST',
      body: JSON.stringify({ consent_type: key, granted: nextVal }),
    }).catch(() => {});
    setMsg(`Consent updated: ${key} = ${nextVal ? 'Granted' : 'Revoked'}.`);
  };

  const handleExport = async () => {
    if (!user) return setMsg('Please sign in to export your personal data.');
    const data = await apiFetch('/privacy/export');
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'smartbuy-my-data-export.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleClearActivity = async () => {
    if (!user) return setMsg('Please sign in first.');
    await apiFetch('/privacy/account-data?scope=activity', { method: 'DELETE' });
    setMsg('Cleared your optional scan logs, voice logs, search history, and AI chat history.');
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="rounded-2xl bg-slate-900 p-6 text-white">
        <h1 className="flex items-center gap-2 text-2xl font-bold"><ShieldCheck className="h-6 w-6 text-emerald-400" /> Privacy, DPDP Consent & Legal Disclosures</h1>
        <p className="mt-1 text-xs text-slate-300">Aligned with Indian Digital Personal Data Protection (DPDP) principles, data honesty rules, and accessibility guidelines.</p>
      </div>

      {msg && <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">{msg}</div>}

      <div className="grid gap-6 md:grid-cols-2">
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs shadow-xs">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900"><Lock className="h-4 w-4 text-blue-600" /> Granular Consent Controls</h2>
          {(['camera', 'microphone', 'location', 'personalization'] as const).map((k) => (
            <label key={k} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div>
                <div className="font-bold capitalize text-slate-900">{k} Access</div>
                <div className="text-[11px] text-slate-500">Images and voice audio are never stored unless opted in.</div>
              </div>
              <input type="checkbox" checked={consents[k]} onChange={() => toggleConsent(k)} className="h-4 w-4" />
            </label>
          ))}
          <div className="flex flex-wrap gap-2 pt-2">
            <button onClick={handleExport} className="flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 font-semibold text-white hover:bg-blue-700">
              <Download className="h-3.5 w-3.5" /> Export My Data (JSON)
            </button>
            <button onClick={handleClearActivity} className="flex items-center gap-1.5 rounded-xl border border-rose-300 bg-white px-3.5 py-2 font-semibold text-rose-600 hover:bg-rose-50">
              <Trash2 className="h-3.5 w-3.5" /> Delete Activity Logs
            </button>
          </div>
        </div>

        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 text-xs text-slate-700 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">Data Honesty & Badge Policy</h2>
          <ul className="space-y-2">
            <li><span className="rounded bg-emerald-100 px-2 py-0.5 font-bold text-emerald-800">LIVE VERIFIED</span> — Fetched live from authorized marketplace/brand APIs.</li>
            <li><span className="rounded bg-blue-100 px-2 py-0.5 font-bold text-blue-800">PARTNER DATA</span> — Supplied via official affiliate feeds.</li>
            <li><span className="rounded bg-violet-100 px-2 py-0.5 font-bold text-violet-800">MANUALLY VERIFIED</span> — Checked directly against official portals by moderators.</li>
            <li><span className="rounded bg-slate-200 px-2 py-0.5 font-bold text-slate-800">DEMO DATA</span> — Realistic development catalog used when partner API keys are absent.</li>
            <li><span className="rounded bg-amber-100 px-2 py-0.5 font-bold text-amber-800">ESTIMATED</span> — Statistical projections or seasonal windows; never guaranteed.</li>
          </ul>
          <div className="border-t border-slate-100 pt-3">
            <h3 className="font-bold text-slate-900">Affiliate Disclosure & Neutrality</h3>
            <p className="mt-1">SmartBuy AI redirects users via outbound links (`rel="noopener noreferrer sponsored"`) and may earn affiliate commissions. Affiliate partnerships never alter rankings or the "Best Price" badge.</p>
          </div>
          <div className="border-t border-slate-100 pt-3">
            <h3 className="font-bold text-slate-900">Accessibility & Terms</h3>
            <p className="mt-1">WCAG AA contrast, full keyboard controls, ARIA labels, RTL layout for Urdu, and reduced-motion support are enforced across all views.</p>
          </div>
        </div>
      </div>
    </div>
  );
};
