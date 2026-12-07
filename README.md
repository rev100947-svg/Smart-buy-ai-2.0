# SmartBuy AI V2.0 — Right Product. Right Platform. Right Time.

Production-oriented, multilingual (**12 Indian languages including RTL Urdu**), camera- and voice-enabled AI shopping intelligence platform built for India (`INR ₹`).

## What's New in Version 2.0
- **Dynamic Filters & Natural-Language Search**: URL-synced sidebar/drawer filters, schema-driven category spec filters, typo tolerance, Hindi/Telugu transliteration synonyms, autocomplete, and saved searches.
- **12 Languages + RTL Support**: English, Hindi, Telugu, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia, and Urdu (automatic RTL layout switching), localized ₹ grouping, and on-demand translation with machine-translation labels.
- **9 AI Assistant Modes**: Quick, Expert, Budget, Compare, Deal Hunter, Explain Like I'm New, Voice, Camera, and Gift — all strictly grounded in verified database records with prompt-injection defenses.
- **Expanded Catalog & Bulk Import**: 18 categories across electronics, gaming, smart home, home appliances, mobility/EV, fashion, fitness, and furniture with GTIN/EAN identifiers, CSV/JSON bulk import, and duplicate matching review queue.
- **Live Object Check (`/scan`)**: Multi-stage camera pipeline (BarcodeDetector/GTIN -> OCR label match -> configurable Vision provider -> catalog match) with explicit consent, active indicator, front/back switch, torch, and zero invented prices for unrecognized products.
- **Voice Command Overlay**: Web Speech API push-to-talk + backend router, editable live transcripts, explicit confirmation for watchlist/alert actions, and TTS speed/mute controls.
- **YouTube Video Hub, Unified Reviews, Buy-Anywhere & Customer Care (`/support`)**: Official YouTube Data API v3 adapter, weighted review aggregation, tracked outbound links (`rel="noopener noreferrer sponsored"`), verified customer care + India NCH (`1915`) directory, AI guided complaint drafts, and DPDP Privacy/Consent center (`/legal`).

## Local Setup (Windows / macOS / Linux)

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`.

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Demo Credentials
- **Shopper**: `demo@smartbuy.ai` / `Demo@1234`
- **Admin**: `admin@smartbuy.ai` / `Admin@1234`

## Automated Testing
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Frontend type-check & production bundle:
```powershell
cd frontend
npm run build
```

## Documentation Index
- [Architecture](file:///c:/Users/kotha/Documents/SMARTBUY%20AI%202.0/docs/architecture.md)
- [Database Schema](file:///c:/Users/kotha/Documents/SMARTBUY%20AI%202.0/docs/database.md)
- [API Reference](file:///c:/Users/kotha/Documents/SMARTBUY%20AI%202.0/docs/api.md)
- [Deployment, Integrations, Translation & Data Import Guide](file:///c:/Users/kotha/Documents/SMARTBUY%20AI%202.0/docs/deployment.md)
