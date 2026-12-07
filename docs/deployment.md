# SmartBuy AI V2.0 — Deployment, Integrations, Translations & Privacy Guide

## 1. Vercel Full-Stack Deployment
- `vercel.json` builds `frontend/dist` (`cd frontend && npm run build`) and routes `/api/*` and `/health` to `api/index.py` (FastAPI Python Serverless Function).
- Root `requirements.txt` contains lean dependencies (< 35 MB uncompressed) and excludes `.venv`, `frontend`, `tests`, and `*.db`.
- **Production Persistence Note:** Configure a managed PostgreSQL `DATABASE_URL` and `SECRET_KEY` / `JWT_SECRET` in Vercel Environment Variables; without `DATABASE_URL`, `/tmp/smartbuy.db` is ephemeral per serverless instance.

## 2. Obtaining Official API & AI Credentials (Server-Side Only)
Never expose any key in `frontend/`. Set keys in `.env` or host environment variables:
- **YouTube Data API v3 (`YOUTUBE_API_KEY`)**: Google Cloud Console -> APIs & Services -> Enable YouTube Data API v3 -> Create restricted API key. Unset triggers labeled `DEMO DATA` links.
- **LLM & Vision (`GEMINI_API_KEY`, `VISION_API_KEY`, `OPENAI_API_KEY`)**: Google AI Studio or OpenAI API platform.
- **Speech (`STT_API_KEY`, `TTS_API_KEY`)**: Optional cloud speech providers; browser Web Speech API and SpeechSynthesis act as free zero-key fallbacks.
- **Official Marketplace APIs**: Amazon PA-API 5.0 (`AMAZON_PA_*`), Flipkart Affiliate API (`FLIPKART_AFFILIATE_*`), Croma, Reliance Digital. Missing keys safely activate clearly labeled `DEMO DATA` adapters.

## 3. Adding Languages (Translation Contribution Guide)
1. Add the language record (`code`, `name`, `native_name`, `is_rtl`) in `LanguageConfig` (`seed_v2.py` or DB insert).
2. Add UI key strings in `frontend/src/utils/i18n.ts` and `backend/app/core/translations_catalog.py`.
3. Machine-translated dynamic content in the `translations` table carries `is_machine_translated=true` and can be marked `reviewed_by_human=true` by moderators.

## 4. Bulk Catalog Import Guide
Admins can upload JSON or CSV via `/admin` (**Bulk Import** tab) or `POST /api/v1/admin/products/import` with columns:
`name,slug,model_number,brand,category_slug,gtin,price,mrp,platform_code`
Duplicate GTINs/slugs are automatically skipped/flagged for review.

## 5. Privacy & DPDP Act Compliance
- Camera frames (`POST /api/v1/scan/identify`) and voice transcripts (`POST /api/v1/voice/command`) are **not persisted by default** unless `save_scan_opt_in` / explicit user consent is granted.
- Users can toggle granular consents, download a JSON copy of their account data (`GET /api/v1/privacy/export`), and delete optional scan/voice/search/chat logs (`DELETE /api/v1/privacy/account-data`) at `/legal`.
