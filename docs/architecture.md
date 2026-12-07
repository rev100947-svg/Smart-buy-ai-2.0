# SmartBuy AI — System Architecture

## Overview
SmartBuy AI is a modular shopping intelligence platform for India (INR ₹) built with:
- **Frontend**: React 19, TypeScript, Tailwind CSS v4 (Navy & White + Blue/Violet design system), Recharts, React Router.
- **Backend**: Python 3.12 + FastAPI + Pydantic v2 + JWT Auth + Sliding-Window Rate Limiting.
- **AI / ML Services (`backend/app/ai/`)**:
  - `ProductSearchService`: Natural-language filter extraction + pure-Python TF-IDF semantic matching.
  - `PriceAnalysisService` & `PriceForecastService`: Historical window analytics (7D/30D/90D/6M/1Y), Buy/Wait/Neutral recommendation engine, and EWMA + Ridge regression price-drop forecasting with 7-day naive baseline comparison.
  - `DealDetectionService` & `OfferStackingService`: Inflated MRP detection and mutually-exclusive offer-stack calculation.
  - `ReviewAnalysisService`: TF-IDF duplicate review detection, burst/polarization anomaly flags, and explicit limitations reporting.
  - `SmartBuyScoringService`, `TotalCostOfOwnershipService`, `PurchaseRiskService`, `BudgetOptimizationService`, `ShoppingAssistantService` (with optional Gemini/OpenAI phrasing enhancement).
- **Marketplace Connectors (`backend/app/integrations/marketplaces/`)**: Modular adapter pattern (`AmazonIndiaConnector`, `FlipkartConnector`, `CromaConnector`, `RelianceDigitalConnector`) with honest `DEMO DATA` vs `LIVE VERIFIED` labeling.
