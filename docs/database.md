# SmartBuy AI V2.0 — Database Schema

Managed via SQLAlchemy 2.0 (`backend/app/models/models.py`) and Alembic migrations (`backend/migrations/`).

## Version 1 Tables (Retained)
- **Users & Auth**: `users`, `user_profiles`, `password_reset_tokens`, `audit_logs`
- **Catalog & Marketplaces**: `brands`, `categories`, `platforms`, `sellers`, `products`, `product_variants`, `product_specifications`, `product_listings`, `price_history`, `offers`, `coupons`, `offer_eligibilities`
- **Intelligence & Personalization**: `reviews`, `review_analyses`, `recommendations`, `price_predictions`, `product_videos`, `sale_events`, `system_settings`, `wishlists`, `wishlist_items`, `price_alerts`, `notifications`, `purchase_records`, `saved_comparisons`, `recently_viewed`, `search_history`, `ai_conversations`, `ai_messages`

## Version 2 Tables (Migration `0fb5df634a31`)
- **Taxonomy, Search & Identifiers**: `category_spec_schemas`, `saved_searches`, `product_identifiers`, `product_matches`, `product_images`
- **Multilingual & AI Modes**: `languages` (12 seeded including RTL Urdu), `translations`, `ai_modes` (9 modes), `blocked_channels`
- **Unified Reviews, Support & Feedback**: `review_votes`, `review_reports`, `platform_feedback`, `data_reports`, `support_contacts`, `service_centers`, `support_policies`, `outbound_clicks`
- **Camera, Voice & DPDP Privacy**: `scan_sessions`, `scan_results`, `voice_command_logs`, `consent_records`, `uncatalogued_requests`
