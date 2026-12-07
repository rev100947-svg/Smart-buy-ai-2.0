import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Mic, MicOff, Pause, Play, Square, Volume2, VolumeX, X } from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Language, SPEECH_LANG_MAP } from '../utils/i18n';

const SAMPLE_VOICE_COMMANDS = [
  'Search for smartphones under 25,000',
  'Show only 5G phones with 8GB RAM',
  'Switch to Hindi',
  'Open customer care',
  'Scan this product',
  'Set a price alert at 40000',
];

export const VoiceAssistantOverlay: React.FC = () => {
  const { voiceOpen, setVoiceOpen, language, setLanguage, activeProductId, user } = useAuth();
  const navigate = useNavigate();
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [statusMsg, setStatusMsg] = useState('Push-to-talk ready. Audio is processed locally and NOT stored by default.');
  const [routedResult, setRoutedResult] = useState<any>(null);
  const [ttsMuted, setTtsMuted] = useState(false);
  const [ttsRate, setTtsRate] = useState(1.0);
  const [saveTranscriptOptIn, setSaveTranscriptOptIn] = useState(false);

  if (!voiceOpen) return null;

  const speakText = (text: string) => {
    if (ttsMuted || !('speechSynthesis' in window) || !text) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = SPEECH_LANG_MAP[language] || 'en-IN';
    utter.rate = ttsRate;
    window.speechSynthesis.speak(utter);
  };

  const runCommand = async (rawText = transcript, confirmed = false) => {
    if (!rawText.trim()) {
      setStatusMsg('No speech detected. Type a command or tap Push-to-Talk.');
      return;
    }
    try {
      const res = await apiFetch<any>('/voice/command', {
        method: 'POST',
        body: JSON.stringify({
          transcript: rawText,
          language,
          current_product_id: activeProductId,
          save_transcript_opt_in: saveTranscriptOptIn,
        }),
      });
      setRoutedResult(res);
      setStatusMsg(res.spoken_summary || 'Command processed.');
      speakText(res.spoken_summary);

      if (res.requires_confirmation && !confirmed) {
        return; // Wait for explicit confirmation button click
      }

      if (res.action_type === 'switch_language' && res.params?.language) {
        setLanguage(res.params.language as Language);
      } else if (res.action_type === 'open_camera') {
        setVoiceOpen(false);
        navigate('/scan');
      } else if (res.action_type === 'open_support') {
        setVoiceOpen(false);
        navigate('/support');
      } else if (res.action_type === 'compare') {
        setVoiceOpen(false);
        navigate('/compare');
      } else if (res.action_type === 'filter' || res.action_type === 'search') {
        setVoiceOpen(false);
        navigate(`/?q=${encodeURIComponent(rawText)}`);
      } else if ((res.action_type === 'buy_wait' || res.action_type === 'lowest_price') && activeProductId) {
        const bw = await apiFetch<any>(`/products/${activeProductId}/buy-wait`);
        const msg = `Buy/Wait Verdict: ${bw.verdict}. Current price ₹${Math.round(bw.current_price).toLocaleString('en-IN')}.`;
        setStatusMsg(msg);
        speakText(msg);
      } else if (res.action_type === 'wishlist_add' && confirmed && res.params?.product_id) {
        if (!user) {
          setStatusMsg('Please sign in first to add items to your watchlist.');
        } else {
          await apiFetch('/wishlist', { method: 'POST', body: JSON.stringify({ product_id: res.params.product_id }) });
          setStatusMsg('Confirmed: Added to your SmartBuy Watchlist!');
        }
      } else if (res.action_type === 'price_alert' && confirmed) {
        if (!user) {
          setStatusMsg('Please sign in first to set a price alert.');
        } else {
          const pid = res.params?.product_id || 1;
          await apiFetch('/alerts', {
            method: 'POST',
            body: JSON.stringify({ product_id: pid, condition_type: 'below_target', target_price: res.params?.target_price || 25000, channels: ['in_app'] }),
          });
          setStatusMsg('Confirmed: Price alert created!');
        }
      }
    } catch (e: any) {
      setStatusMsg(e.message || 'Voice command error.');
    }
  };

  const startPushToTalk = () => {
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      setStatusMsg('Browser Web Speech API not available here — type your command below as fallback.');
      return;
    }
    const rec = new SpeechRec();
    rec.lang = SPEECH_LANG_MAP[language] || 'en-IN';
    rec.interimResults = true;
    setListening(true);
    setStatusMsg('Listening... speak naturally (English, Hindi, Telugu, or mixed Hinglish).');
    rec.onresult = (e: any) => {
      const txt = Array.from(e.results).map((r: any) => r[0].transcript).join(' ');
      setTranscript(txt);
      if (e.results[e.results.length - 1].isFinal) {
        setListening(false);
        runCommand(txt, false);
      }
    };
    rec.onerror = (ev: any) => {
      setListening(false);
      setStatusMsg(ev.error === 'not-allowed' ? 'Microphone permission denied. Enable mic access or type below.' : 'No clear speech captured. Try again or edit text below.');
    };
    rec.onend = () => setListening(false);
    rec.start();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-xs" role="dialog" aria-modal="true" aria-label="Voice Command Assistant">
      <div className="w-full max-w-lg rounded-2xl border border-slate-700 bg-white p-6 text-slate-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <span className={`flex h-8 w-8 items-center justify-center rounded-xl ${listening ? 'bg-rose-600 text-white' : 'bg-blue-600 text-white'}`}>
              {listening ? <Mic className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
            </span>
            <div>
              <h2 className="text-sm font-bold text-slate-900">SmartBuy Voice Command Router</h2>
              <p className="text-[11px] text-slate-500">Push-to-talk • Active language: {language.toUpperCase()}</p>
            </div>
          </div>
          <button onClick={() => setVoiceOpen(false)} aria-label="Close Voice Overlay" className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700">
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Waveform indicator (reduced-motion safe) */}
        <div className="my-4 flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-900 p-4 text-white">
          <div className="flex h-8 items-center gap-1.5">
            {[16, 28, 22, 32, 20, 26, 14].map((h, i) => (
              <span
                key={i}
                style={{ height: listening ? `${h}px` : '6px' }}
                className={`w-1.5 rounded-full transition-all duration-300 motion-reduce:transition-none ${listening ? 'bg-blue-400' : 'bg-slate-600'}`}
              />
            ))}
          </div>
          <button
            type="button"
            onClick={startPushToTalk}
            className={`mt-3 flex items-center gap-2 rounded-full px-5 py-2 text-xs font-semibold shadow-sm ${listening ? 'bg-rose-600 text-white' : 'bg-gradient-to-r from-blue-600 to-violet-600 text-white hover:opacity-95'}`}
          >
            {listening ? <><MicOff className="h-4 w-4" /> Listening...</> : <><Mic className="h-4 w-4" /> Push to Speak</>}
          </button>
        </div>

        {/* Editable visible transcript */}
        <div className="space-y-2">
          <label className="block text-[11px] font-semibold text-slate-600">Visible & Editable Transcript (edit before executing):</label>
          <div className="flex gap-2">
            <input
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              placeholder='Try: "Search for smartphones under 25,000"'
              className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 focus:border-blue-600 focus:outline-none"
            />
            <button onClick={() => runCommand(transcript, false)} className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">
              Run
            </button>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {SAMPLE_VOICE_COMMANDS.map((cmd) => (
            <button
              key={cmd}
              onClick={() => {
                setTranscript(cmd);
                runCommand(cmd, false);
              }}
              className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[10px] text-slate-700 hover:border-blue-500"
            >
              "{cmd}"
            </button>
          ))}
        </div>

        <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
          <div className="font-semibold text-slate-800">{statusMsg}</div>
          {routedResult?.requires_confirmation && (
            <div className="mt-2 flex items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 p-2.5 text-amber-900">
              <span>Action <strong>{routedResult.action_type}</strong> modifies your data. Confirm?</span>
              <button
                onClick={() => runCommand(transcript, true)}
                className="flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700"
              >
                <CheckCircle2 className="h-3.5 w-3.5" /> Confirm
              </button>
            </div>
          )}
        </div>

        {/* TTS & Privacy controls */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-[11px] text-slate-600">
          <div className="flex items-center gap-1.5">
            <button onClick={() => speakText(statusMsg)} title="Play" className="rounded border border-slate-200 p-1 hover:border-blue-500"><Play className="h-3 w-3" /></button>
            <button onClick={() => 'speechSynthesis' in window && window.speechSynthesis.pause()} title="Pause" className="rounded border border-slate-200 p-1 hover:border-blue-500"><Pause className="h-3 w-3" /></button>
            <button onClick={() => 'speechSynthesis' in window && window.speechSynthesis.cancel()} title="Stop" className="rounded border border-slate-200 p-1 hover:border-blue-500"><Square className="h-3 w-3" /></button>
            <select value={ttsRate} onChange={(e) => setTtsRate(Number(e.target.value))} className="rounded border border-slate-200 bg-white px-1.5 py-0.5">
              <option value={0.8}>0.8x</option>
              <option value={1.0}>1.0x</option>
              <option value={1.25}>1.25x</option>
              <option value={1.5}>1.5x</option>
            </select>
            <button onClick={() => setTtsMuted((v) => !v)} className="flex items-center gap-1 rounded border border-slate-200 px-2 py-0.5">
              {ttsMuted ? <><VolumeX className="h-3 w-3" /> Muted</> : <><Volume2 className="h-3 w-3" /> Spoken</>}
            </button>
          </div>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={saveTranscriptOptIn} onChange={(e) => setSaveTranscriptOptIn(e.target.checked)} />
            Opt-in save transcript
          </label>
        </div>
      </div>
    </div>
  );
};
