# SmartBuy AI — Version 2.0 Architecture Report & Progress Tracker

> **Tagline:** Right Product. Right Platform. Right Time.  
> **Primary Market:** India (INR ₹, 12 Supported Languages including RTL Urdu)

---

## 1. Existing Project Architecture Report (Baseline Audit)

- **Frontend (`frontend/`):** React 19, TypeScript, Vite 6, Tailwind CSS 4, React Router v7, Recharts, Lucide Icons. Deployed statically via `frontend/dist`.
- **Backend (`backend/`):** Python FastAPI (`0.115.6`), Pydantic v2 validation, SQLAlchemy 2.0 ORM, Alembic migrations, PyJWT + bcrypt authentication, modular routers (`auth`, `products`, `intelligence`, `user_actions`, `admin`), pure-Python AI/ML utilities (`math_utils`, `product_search`, `price_engine`, `review_intelligence`, `scoring_and_risk`), and Vercel serverless entry point (`api/index.py`).
- **Database:** SQLite locally / `/tmp/smartbuy.db` serverless fallback, PostgreSQL-compatible schema via `DATABASE_URL` and Alembic.
- **Caching & Workers:** In-memory cache with optional Redis (`REDIS_URL`), background price alert evaluation worker (`price_monitor.py`).

## 2. Feature Completion Report (Version 1 Baseline vs Version 2.0 Target)

| Module | V1 Status | V2.0 Upgrade Scope |
|---|---|---|
| User Auth & RBAC | Completed | Add password reset UI polish, DPDP consent ledger, data export & deletion |
| Smart Homepage & Discovery | Basic search + category pills | Reusable dynamic filter engine (universal + category spec schemas), URL state, mobile drawer, autocomplete, saved searches, mic & camera triggers |
| Multilingual (6.2) | Basic EN/TE/HI toggle | Expand to **12 languages** (`en, hi, te, ta, kn, ml, mr, bn, gu, pa, or, ur`), RTL Urdu support, localized formatting, backend translation cache with clear machine-translation badges |
| AI Assistant & Modes (6.3) | Single default chat mode | **9 AI Modes** (`quick, expert, budget, compare, deal_hunter, explain_new, voice, camera, gift`), prompt-injection sanitization, grounded citations, conversation delete |
| Expanded Catalog (6.4) | 12 categories, 17 products | Parent/child taxonomy tree, `category_spec_schemas`, 32+ seeded products with variants & barcodes/GTINs, admin CSV/JSON bulk import/export & duplicate match queue |
| YouTube & Video Hub (6.5) | Static links | Official YouTube Data API v3 adapter + caching + quota fallback, tabs (Expert/Unboxing/Comparison/Long-Term/Guides/Regional), channel blocklist, admin pin/hide |
| Unified Reviews & Feedback (6.5.1) | Basic product reviews | Unified sources (`platform, smartbuy_user, video, editorial`), weighted combined rating formula display, helpful votes, abuse/report moderation, Platform Feedback tickets & Data Reports |
| Buy on Any Platform (6.6) | Comparison table | Pluggable adapter registry (+Tata CLiQ, Vijay Sales, Myntra, JioMart), sticky "Where to buy", `rel="noopener noreferrer sponsored"` affiliate disclosure, tracked `/outbound/{listing_id}` |
| Customer Care Directory (6.6.1) | Missing | Verified brand/platform directory, India National Consumer Helpline (`1915`), service center locator, AI guided help flows, multilingual complaint draft helper, report outdated |
| Live Object Check (6.7) | Missing | Camera guide frame, front/back switch, torch, BarcodeDetector/ZXing-compatible GTIN lookup, OCR label match, configurable Vision provider, confidence confirmation, zero-invented-price rule, opt-in storage |
| Voice Commands (6.8) | Basic mic input on Home | Global Voice Overlay with live transcript, waveform, push-to-talk, 12-intent NLU command router, explicit confirmation for data mutations, TTS playback & speed control |
| Legal, Privacy & PWA | Partial footer note | Legal & Privacy Center (DPDP consent toggles, export, deletion, Terms, Affiliate Disclosure, Data-Status policy, Accessibility), PWA manifest |

---

## 3. Database Architecture Proposal

**Version 1 Tables Retained:** `users`, `user_profiles`, `brands`, `categories`, `platforms`, `sellers`, `products`, `product_variants`, `product_specifications`, `product_listings`, `price_history`, `offers`, `coupons`, `offer_eligibilities`, `reviews`, `review_analyses`, `recommendations`, `price_predictions`, `wishlists`, `wishlist_items`, `price_alerts`, `notifications`, `purchase_records`, `search_history`, `shopping_sessions`, `sale_events`, `audit_logs`, `product_videos`, `saved_comparisons`, `recently_viewed`, `system_settings`, `ai_conversations`, `ai_messages`, `password_reset_tokens`.

**Version 2 Tables Added (Migration `2b4d9a1c3f80`):**
`category_spec_schemas`, `saved_searches`, `product_identifiers`, `product_matches`, `product_images`, `languages`, `translations`, `ai_modes`, `blocked_channels`, `review_votes`, `review_reports`, `platform_feedback`, `data_reports`, `support_contacts`, `service_centers`, `support_policies`, `outbound_clicks`, `scan_sessions`, `scan_results`, `voice_command_logs`, `consent_records`.

---

## 4. Required APIs & Environment Variables (Backend Only)

- **Marketplace:** `AMAZON_PA_ACCESS_KEY`, `AMAZON_PA_SECRET_KEY`, `AMAZON_PARTNER_TAG`, `FLIPKART_AFFILIATE_ID`, `FLIPKART_AFFILIATE_TOKEN`, `CROMA_API_KEY`, `RELIANCE_DIGITAL_API_KEY`
- **Multimedia & AI:** `GEMINI_API_KEY`, `OPENAI_API_KEY`, `VISION_API_KEY`, `STT_API_KEY`, `TTS_API_KEY`, `YOUTUBE_API_KEY`
- **Infrastructure:** `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `EMAIL_SMTP_*`

---

## 5. Development Phase Checklist (Phases 1 – 9)

### Phase 1 — Foundation
- [x] Inspect project architecture, V1 baseline, and deployment pipeline
- [x] Upgrade `i18n` framework to 12 languages + RTL Urdu + Indian currency/date formatting
- [x] Update `.env.example`, config, and rate limiters (AI/scan/voice/feedback)

### Phase 2 — Core Shopping & Catalog
- [x] Parent/child category taxonomy + `category_spec_schemas`
- [x] Reusable dynamic filter engine (`GET /api/v1/products`, `GET /api/v1/categories/{id}/filters`) + URL-synced filter panel/drawer
- [x] Typo-tolerant, transliteration-aware search + autocomplete + saved searches
- [x] Expanded V2 seed catalog (multi-category, multi-variant, GTIN/EAN/ASIN identifiers) + bulk CSV/JSON import/export & match review queue

### Phase 3 — Price Intelligence & Buy-Anywhere Links
- [x] Pluggable marketplace adapters (`fetch_product`, `fetch_price`, `fetch_offers`, `health_check`)
- [x] Multi-platform "Where to buy" table + `GET /api/v1/outbound/{listing_id}` tracked redirect + affiliate disclosure

### Phase 4 — AI Intelligence & Unified Reviews
- [x] 9 AI Modes (`ai_modes`) + prompt-injection defenses + grounded citations + conversation delete
- [x] Unified Reviews Hub (multi-source aggregation, weighted rating math, helpful votes, moderation reports)
- [x] Platform Feedback tickets & Data Reports ("Report incorrect data")

### Phase 5 — Multimedia, Support & Translation
- [x] YouTube Data API v3 adapter + caching + pin/hide/blocklist controls + Video Hub UI
- [x] Customer Care & After-Sales Support Directory + Service Centers + India NCH portal + Guided Help Flows + Complaint Draft Generator
- [x] On-demand translation service (`POST /api/v1/translate`) with explicit machine-translation labels

### Phase 6 — Camera & Voice
- [x] Live Object Check (`/scan`, `/api/v1/scan/identify`, `/scan/confirm`, `/scan/submit-uncatalogued`)
- [x] Voice Overlay + Web Speech fallback + `/api/v1/voice/{transcribe,speak,command}` + edit-before-confirm safety

### Phase 7 — Personalization, Privacy & Legal
- [x] DPDP Privacy & Consent Center (`/legal`, `/privacy/{consents,export,account-data}`)
- [x] PWA Web App Manifest + accessible UI tabs on Product Detail page

### Phase 8 — Administration
- [x] Admin V2 dashboard tabs (Bulk Import, Product Matches, Feedback/Data Reports, Support Contacts, Video Controls, AI Modes, Scan Quality)

### Phase 9 — Automated QA & Vercel Production Deployment
- [x] Expand `pytest` suite covering all V2 features and privacy/honesty guarantees
- [x] Build frontend (`tsc -b && vite build`), deploy to Vercel, and verify public URL
