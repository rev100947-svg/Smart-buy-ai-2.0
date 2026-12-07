import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, Camera, CheckCircle2, Flashlight, RefreshCw, ScanBarcode, ShieldCheck, Trash2, Upload } from 'lucide-react';
import { apiFetch } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { formatINR } from '../utils/i18n';

const DEMO_BARCODES = [
  { code: '0195949556611', label: 'Apple Watch Series 10 GTIN' },
  { code: '8901234560011', label: 'Xiaomi 14 Civi 5G GTIN' },
  { code: '4897098687550', label: 'TP-Link Archer AX53 GTIN' },
];

export const CameraScanPage: React.FC = () => {
  const { user } = useAuth();
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [cameraConsent, setCameraConsent] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [facingMode, setFacingMode] = useState<'environment' | 'user'>('environment');
  const [torchOn, setTorchOn] = useState(false);
  const [cameraErr, setCameraErr] = useState('');
  const [barcode, setBarcode] = useState('');
  const [ocrText, setOcrText] = useState('');
  const [saveOptIn, setSaveOptIn] = useState(false);
  const [loading, setLoading] = useState(false);
  const [scanResult, setScanResult] = useState<any>(null);
  const [selectedVariant, setSelectedVariant] = useState<Record<number, number>>({});
  const [submitName, setSubmitName] = useState('');
  const [submitMsg, setSubmitMsg] = useState('');

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
    setTorchOn(false);
  };

  useEffect(() => {
    return () => stopCamera();
  }, []);

  const startCamera = async (mode = facingMode) => {
    if (!cameraConsent) {
      setCameraErr('Please grant explicit camera consent below before activating your camera.');
      return;
    }
    setCameraErr('');
    stopCamera();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: mode } });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setCameraActive(true);
      await apiFetch('/privacy/consents', { method: 'POST', body: JSON.stringify({ consent_type: 'camera', granted: true }) }).catch(() => {});
    } catch {
      setCameraErr('Camera access blocked or unavailable on this device. Use Image Upload, Barcode, or OCR text below.');
      setCameraActive(false);
    }
  };

  const toggleTorch = async () => {
    const track = streamRef.current?.getVideoTracks()?.[0];
    if (!track) return;
    try {
      const next = !torchOn;
      await (track as any).applyConstraints({ advanced: [{ torch: next }] });
      setTorchOn(next);
    } catch {
      setCameraErr('Hardware flash/torch is not supported on this browser/device.');
    }
  };

  const runIdentify = async (payload: { barcode?: string; ocr_text?: string; image_base64?: string; filename_hint?: string }) => {
    setLoading(true);
    try {
      const res = await apiFetch('/scan/identify', {
        method: 'POST',
        body: JSON.stringify({ ...payload, save_scan_opt_in: saveOptIn }),
      });
      setScanResult(res);
    } catch (e: any) {
      setCameraErr(e.message);
    } finally {
      setLoading(false);
    }
  };

  const captureSingleFrame = async () => {
    if (!videoRef.current || !cameraActive) return;
    // Try native BarcodeDetector first if available in Chrome/Android
    if ('BarcodeDetector' in window) {
      try {
        const detector = new (window as any).BarcodeDetector({ formats: ['ean_13', 'ean_8', 'upc_a', 'qr_code', 'code_128'] });
        const codes = await detector.detect(videoRef.current);
        if (codes?.length > 0 && codes[0].rawValue) {
          setBarcode(codes[0].rawValue);
          await runIdentify({ barcode: codes[0].rawValue, ocr_text: ocrText || undefined });
          return;
        }
      } catch {
        // fallback cleanly to image frame
      }
    }
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
      const dataUrl = canvas.toDataURL('image/jpeg', 0.8);
      await runIdentify({ barcode: barcode || undefined, ocr_text: ocrText || undefined, image_base64: dataUrl });
    }
  };

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 3 * 1024 * 1024) {
      setCameraErr('Image exceeds 3 MB limit.');
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      runIdentify({
        image_base64: String(reader.result),
        filename_hint: file.name,
        ocr_text: ocrText || undefined,
      });
    };
    reader.readAsDataURL(file);
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div className="rounded-2xl border border-slate-200 bg-slate-900 p-6 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="flex items-center gap-2 text-2xl font-bold"><Camera className="h-6 w-6 text-violet-400" /> Live Object Check: Camera & Barcode Lookup</h1>
            <p className="mt-1 text-xs text-slate-300">
              Pipeline order: 1. Barcode/GTIN Scan → 2. Label OCR Text → 3. Vision AI → 4. Catalog Match. Never invents prices for unrecognized items.
            </p>
          </div>
          {cameraActive && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-3 py-1 text-xs font-bold text-emerald-300">
              <span className="h-2 w-2 rounded-full bg-emerald-400" /> CAMERA ACTIVE
            </span>
          )}
        </div>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-700 bg-slate-800/70 p-3 text-xs text-slate-200">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-400" />
            <span>Privacy Guarantee: Single frames only. Images are deleted immediately after processing unless you opt in. Face recognition is disabled.</span>
          </div>
          <label className="flex items-center gap-2 font-semibold text-blue-200">
            <input type="checkbox" checked={cameraConsent} onChange={(e) => setCameraConsent(e.target.checked)} />
            Allow Camera Access
          </label>
        </div>
      </div>

      {cameraErr && <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs font-medium text-amber-900">{cameraErr}</div>}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Viewfinder & Hardware Controls */}
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="relative flex h-72 items-center justify-center overflow-hidden rounded-xl bg-slate-950">
            <video ref={videoRef} autoPlay playsInline muted className={`h-full w-full object-cover ${cameraActive ? 'block' : 'hidden'}`} />
            {!cameraActive && (
              <div className="px-6 text-center text-xs text-slate-400">
                <Camera className="mx-auto mb-2 h-10 w-10 text-slate-600" />
                Tick "Allow Camera Access" above and tap Start Camera, or use Upload Image / Barcode fallback on the right.
              </div>
            )}
            {/* Guide frame */}
            <div className="pointer-events-none absolute inset-6 rounded-2xl border-2 border-dashed border-blue-400/70" />
          </div>

          <div className="flex flex-wrap gap-2">
            {!cameraActive ? (
              <button onClick={() => startCamera()} className="flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">
                <Camera className="h-3.5 w-3.5" /> Start Camera
              </button>
            ) : (
              <>
                <button onClick={captureSingleFrame} disabled={loading} className="flex items-center gap-1.5 rounded-xl bg-violet-600 px-4 py-2 text-xs font-semibold text-white hover:bg-violet-700">
                  Capture & Identify
                </button>
                <button
                  onClick={() => {
                    const next = facingMode === 'environment' ? 'user' : 'environment';
                    setFacingMode(next);
                    startCamera(next);
                  }}
                  className="flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Switch
                </button>
                <button onClick={toggleTorch} className={`flex items-center gap-1 rounded-xl border px-3 py-2 text-xs font-semibold ${torchOn ? 'border-amber-500 bg-amber-50 text-amber-800' : 'border-slate-300 bg-white text-slate-700'}`}>
                  <Flashlight className="h-3.5 w-3.5" /> Flash
                </button>
                <button onClick={stopCamera} className="rounded-xl border border-rose-300 px-3 py-2 text-xs font-semibold text-rose-600">
                  Stop
                </button>
              </>
            )}
          </div>
        </div>

        {/* Barcode / OCR / Image Upload Fallbacks */}
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 text-xs shadow-xs">
          <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900"><ScanBarcode className="h-4 w-4 text-blue-600" /> Barcode / Label OCR / Image Upload Fallback</h2>
          <div>
            <label className="mb-1 block font-semibold text-slate-600">Barcode / GTIN / EAN / ASIN</label>
            <div className="flex gap-2">
              <input value={barcode} onChange={(e) => setBarcode(e.target.value)} placeholder="e.g. 0195949556611" className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
              <button onClick={() => runIdentify({ barcode })} disabled={loading} className="rounded-xl bg-blue-600 px-4 py-2 font-semibold text-white hover:bg-blue-700">
                Scan Code
              </button>
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {DEMO_BARCODES.map((b) => (
                <button
                  key={b.code}
                  onClick={() => {
                    setBarcode(b.code);
                    runIdentify({ barcode: b.code });
                  }}
                  className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] text-slate-700 hover:border-blue-500"
                >
                  Try {b.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1 block font-semibold text-slate-600">Printed Label / Model Name (OCR Input)</label>
            <div className="flex gap-2">
              <input value={ocrText} onChange={(e) => setOcrText(e.target.value)} placeholder="e.g. Sony WH-1000XM5 or MTKM50U" className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900" />
              <button onClick={() => runIdentify({ ocr_text: ocrText })} disabled={loading} className="rounded-xl bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-blue-700">
                Match Label
              </button>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-semibold text-slate-700 hover:border-blue-500">
              <Upload className="h-3.5 w-3.5 text-blue-600" /> Upload Photo
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImageUpload} className="hidden" />
            </label>
            <label className="flex items-center gap-1.5 text-slate-600">
              <input type="checkbox" checked={saveOptIn} onChange={(e) => setSaveOptIn(e.target.checked)} />
              Opt-in save scan history
            </label>
            {user && (
              <button
                onClick={async () => {
                  await apiFetch('/scan/history', { method: 'DELETE' });
                  setCameraErr('Your saved scan history has been deleted.');
                }}
                className="flex items-center gap-1 text-rose-600 hover:underline"
              >
                <Trash2 className="h-3 w-3" /> Clear History
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Results & Confirmation */}
      {scanResult && (
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-slate-900">Recognition Results ({scanResult.method_used.toUpperCase()})</h2>
            <span className="text-[11px] font-medium text-emerald-700">{scanResult.privacy_notice}</span>
          </div>

          {scanResult.confirmation_prompt && (
            <div className="flex items-center gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs font-medium text-amber-900">
              <AlertTriangle className="h-4 w-4 shrink-0" /> {scanResult.confirmation_prompt}
            </div>
          )}

          {scanResult.recognized ? (
            <div className="grid gap-4 md:grid-cols-2">
              {scanResult.candidates.map((c: any) => (
                <div key={c.product_id} className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
                  <div className="flex items-start gap-3">
                    <img src={c.image_url} alt={c.name} className="h-20 w-20 rounded-lg object-cover" />
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <span className="rounded bg-blue-100 px-2 py-0.5 text-[10px] font-bold text-blue-800">
                          Confidence: {Math.round(c.confidence * 100)}%
                        </span>
                        <span className="text-[10px] font-semibold text-slate-500">{c.data_status}</span>
                      </div>
                      <h3 className="mt-1 text-sm font-bold text-slate-900">{c.name}</h3>
                      <div className="mt-1 text-base font-extrabold text-blue-700">{formatINR(c.lowest_price)} <span className="text-[11px] font-normal text-slate-500">on {c.best_platform}</span></div>
                      {c.note && <div className="mt-1 text-[11px] text-slate-500">{c.note}</div>}
                    </div>
                  </div>
                  {c.variant_disambiguation_required && c.variants?.length > 1 && (
                    <div className="mt-3">
                      <label className="block text-[11px] font-semibold text-slate-600">Confirm Variant before checkout:</label>
                      <select
                        value={selectedVariant[c.product_id] || c.variants[0].id}
                        onChange={(e) => setSelectedVariant({ ...selectedVariant, [c.product_id]: Number(e.target.value) })}
                        className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                      >
                        {c.variants.map((v: any) => (
                          <option key={v.id} value={v.id}>{v.name} (MRP {formatINR(v.mrp)})</option>
                        ))}
                      </select>
                    </div>
                  )}
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Link
                      to={`/products/${c.product_id}`}
                      onClick={() => apiFetch('/scan/confirm', { method: 'POST', body: JSON.stringify({ session_token: scanResult.session_token, product_id: c.product_id }) }).catch(() => {})}
                      className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-1.5 font-semibold text-white hover:bg-blue-700"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Confirm & Open Full Intelligence
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs">
              <p className="font-semibold text-slate-800">{scanResult.unrecognized_message}</p>
              <div className="flex flex-wrap gap-2">
                <input
                  value={submitName}
                  onChange={(e) => setSubmitName(e.target.value)}
                  placeholder="Enter product brand/model to submit for admin catalog review..."
                  className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900"
                />
                <button
                  onClick={async () => {
                    if (!submitName.trim()) return;
                    await apiFetch('/scan/submit-uncatalogued', {
                      method: 'POST',
                      body: JSON.stringify({ detected_name: submitName, barcode: barcode || undefined }),
                    });
                    setSubmitMsg('Submitted to Admin Review Queue.');
                    setSubmitName('');
                  }}
                  className="rounded-lg bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-blue-700"
                >
                  Submit Uncatalogued Item
                </button>
              </div>
              {submitMsg && <div className="font-semibold text-emerald-700">{submitMsg}</div>}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
