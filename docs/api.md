# SmartBuy AI V2.0 — REST API Reference (`/api/v1`)

Interactive OpenAPI/Swagger documentation is served at `/docs`.

## Endpoints Overview
- **Auth & Users**: `POST /api/v1/auth/register`, `/login`, `/logout`, `/refresh`, `/forgot-password`, `/reset-password`, `GET /api/v1/auth/me`, `PUT /api/v1/users/profile`, `GET /api/v1/users/recently-viewed`
- **Catalog, Dynamic Filters & Search**:
  - `GET /api/v1/categories`, `GET /api/v1/categories/{id_or_slug}/filters`
  - `GET /api/v1/products` (universal filters + dynamic `filters[spec_key]` + sorting + pagination)
  - `GET /api/v1/search/autocomplete`, `POST /api/v1/search`, `POST /api/v1/search/natural-language`
  - `GET/POST/DELETE /api/v1/searches/saved`, `GET /api/v1/search/history`
  - `GET /api/v1/products/{id}`, `POST /api/v1/products/{id}/view`, `GET /api/v1/comparison`, `GET/POST/DELETE /api/v1/comparisons/saved`
- **Localization & DPDP Privacy**:
  - `GET /api/v1/languages` (12 Indian languages including RTL Urdu)
  - `GET /api/v1/translations/{lang}`, `POST /api/v1/translate`
  - `GET/POST /api/v1/privacy/consents`, `GET /api/v1/privacy/export`, `DELETE /api/v1/privacy/account-data`
- **Price & AI Intelligence**:
  - `GET /api/v1/ai/modes` (9 modes), `POST /api/v1/ai/chat`, `POST /api/v1/ai/assistant`, `GET /api/v1/ai/conversations`, `DELETE /api/v1/ai/conversations/{session_token}`
  - `GET /api/v1/products/{id}/{smartbuy-score,buy-wait,deal-analysis,prices,price-history}`
  - `POST /api/v1/offers/stack`, `POST /api/v1/ai/tco`, `POST /api/v1/budget/optimize`, `GET /api/v1/events/sales`
- **Multimedia, Unified Reviews, Where to Buy, Support & Feedback**:
  - `GET /api/v1/products/{id}/videos` (YouTube Data API v3 + demo fallback + channel blocklist)
  - `GET/POST /api/v1/products/{id}/reviews`, `GET /api/v1/products/{id}/review-summary`, `POST /api/v1/reviews/{id}/{vote,report}`
  - `GET /api/v1/products/{id}/where-to-buy`, `GET /api/v1/outbound/{listing_id}`
  - `GET /api/v1/support`, `GET /api/v1/support/service-centers`, `GET /api/v1/support/{slug}`, `POST /api/v1/support/guided-help`, `POST /api/v1/support/report-outdated`
  - `POST/GET /api/v1/feedback`, `GET /api/v1/feedback/{ticket_code}`, `POST /api/v1/data-reports`
- **Camera Scan & Voice Commands**:
  - `POST /api/v1/scan/identify`, `POST /api/v1/scan/confirm`, `POST /api/v1/scan/submit-uncatalogued`, `GET/DELETE /api/v1/scan/history`
  - `POST /api/v1/voice/transcribe`, `POST /api/v1/voice/speak`, `POST /api/v1/voice/command`
- **Admin Governance (RBAC)**:
  - `GET /api/v1/admin/overview`, `POST /api/v1/admin/products/import`, `GET /api/v1/admin/products/export`, `GET/POST /api/v1/admin/product-matches`, `GET/POST /api/v1/admin/support-contacts`, `GET/POST/PATCH /api/v1/admin/videos`, `POST /api/v1/admin/videos/blocklist`, `GET /api/v1/admin/ai-modes`, `GET/PATCH /api/v1/admin/feedback`, `GET /api/v1/admin/scan-quality`, `PUT /api/v1/admin/scoring-weights`, `POST /api/v1/admin/workers/evaluate-alerts`
