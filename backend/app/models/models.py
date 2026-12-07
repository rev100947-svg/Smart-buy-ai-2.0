from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), default="user", nullable=False)  # user | admin
    is_active = Column(Boolean, default=True, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
    preferred_language = Column(String(16), default="en", nullable=False)  # en | te | hi

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    wishlists = relationship("Wishlist", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("PriceAlert", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    purchases = relationship("PurchaseRecord", back_populates="user", cascade="all, delete-orphan")
    searches = relationship("SearchHistory", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("ShoppingSession", back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base, TimestampMixin):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    persona = Column(String(64), default="budget_conscious", nullable=False)
    preferred_cards = Column(JSON, default=list)  # e.g. ["HDFC", "ICICI", "SBI"]
    preferred_platforms = Column(JSON, default=list)
    score_weights = Column(
        JSON,
        default=lambda: {
            "price_competitiveness": 0.30,
            "review_trust": 0.25,
            "delivery_speed": 0.15,
            "seller_reliability": 0.15,
            "warranty_returns": 0.15,
        },
    )
    notification_prefs = Column(
        JSON,
        default=lambda: {"in_app": True, "email": False, "push": False, "telegram": False, "whatsapp": False},
    )
    telegram_chat_id = Column(String(64), nullable=True)
    default_ai_mode = Column(String(32), default="quick", server_default="quick", nullable=False)
    voice_enabled = Column(Boolean, default=True, server_default="1", nullable=False)
    voice_speed = Column(Float, default=1.0, server_default="1.0", nullable=False)
    consent_camera = Column(Boolean, default=False, server_default="0", nullable=False)
    consent_voice = Column(Boolean, default=False, server_default="0", nullable=False)
    consent_location = Column(Boolean, default=False, server_default="0", nullable=False)
    consent_personalization = Column(Boolean, default=True, server_default="1", nullable=False)

    user = relationship("User", back_populates="profile")


class Brand(Base, TimestampMixin):
    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    reliability_score = Column(Float, default=80.0, nullable=False)
    service_center_coverage = Column(String(64), default="Pan-India", nullable=False)
    logo_url = Column(String(512), nullable=True)

    products = relationship("Product", back_populates="brand")


class Category(Base, TimestampMixin):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    description = Column(Text, nullable=True)
    typical_lifespan_years = Column(Float, default=4.0, nullable=False)
    avg_annual_maintenance_inr = Column(Float, default=1500.0, nullable=False)
    avg_resale_retention_pct = Column(Float, default=0.35, nullable=False)

    products = relationship("Product", back_populates="category")


class Platform(Base, TimestampMixin):
    __tablename__ = "platforms"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, nullable=False, index=True)  # amazon_in, flipkart, croma, reliance_digital
    name = Column(String(120), nullable=False)
    base_url = Column(String(255), nullable=False)
    connector_type = Column(String(64), default="demo_adapter", nullable=False)  # official_api | affiliate | demo_adapter
    is_active = Column(Boolean, default=True, nullable=False)
    reliability_score = Column(Float, default=88.0, nullable=False)
    default_return_days = Column(Integer, default=7, nullable=False)
    last_sync_at = Column(DateTime(timezone=True), nullable=True)
    health_status = Column(String(32), default="healthy", nullable=False)

    listings = relationship("ProductListing", back_populates="platform")
    sellers = relationship("Seller", back_populates="platform")


class Seller(Base, TimestampMixin):
    __tablename__ = "sellers"

    id = Column(Integer, primary_key=True, index=True)
    platform_id = Column(Integer, ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(160), nullable=False)
    rating = Column(Float, default=4.3, nullable=False)
    total_ratings = Column(Integer, default=1000, nullable=False)
    is_authorized = Column(Boolean, default=True, nullable=False)
    fulfillment_type = Column(String(64), default="Platform Fulfilled", nullable=False)

    platform = relationship("Platform", back_populates="sellers")
    listings = relationship("ProductListing", back_populates="seller")

    __table_args__ = (UniqueConstraint("platform_id", "name", name="uq_seller_platform_name"),)


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    model_number = Column(String(120), nullable=False, index=True)
    gtin = Column(String(64), nullable=True, index=True)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    short_description = Column(Text, nullable=False)
    image_url = Column(String(512), nullable=False)
    image_source = Column(String(128), default="Manufacturer Catalog (Demo)", nullable=False)
    launch_year = Column(Integer, default=2025, nullable=False)
    replacement_cycle_months = Column(Integer, default=12, nullable=False)
    newer_model_announced = Column(Boolean, default=False, nullable=False)
    newer_model_name = Column(String(255), nullable=True)
    warranty_months = Column(Integer, default=12, nullable=False)
    power_watts = Column(Float, default=45.0, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)

    brand = relationship("Brand", back_populates="products")
    category = relationship("Category", back_populates="products")
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")
    specifications = relationship("ProductSpecification", back_populates="product", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")
    review_analysis = relationship("ReviewAnalysis", back_populates="product", uselist=False, cascade="all, delete-orphan")


class ProductVariant(Base, TimestampMixin):
    __tablename__ = "product_variants"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    variant_name = Column(String(180), nullable=False)  # e.g. "16GB RAM / 512GB SSD / Arctic Grey"
    sku = Column(String(120), unique=True, nullable=False, index=True)
    attributes = Column(JSON, default=dict)  # {"ram_gb": 16, "storage_gb": 512, "color": "Grey"}
    verified_mrp = Column(Float, nullable=True)
    is_default = Column(Boolean, default=False, nullable=False)

    product = relationship("Product", back_populates="variants")
    listings = relationship("ProductListing", back_populates="variant", cascade="all, delete-orphan")


class ProductSpecification(Base, TimestampMixin):
    __tablename__ = "product_specifications"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    spec_group = Column(String(80), nullable=False)  # Performance, Display, Battery, Connectivity
    spec_key = Column(String(120), nullable=False)
    spec_value = Column(String(255), nullable=False)

    product = relationship("Product", back_populates="specifications")

    __table_args__ = (Index("ix_spec_product_key", "product_id", "spec_key"),)


class ProductListing(Base, TimestampMixin):
    __tablename__ = "product_listings"

    id = Column(Integer, primary_key=True, index=True)
    variant_id = Column(Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False)
    platform_id = Column(Integer, ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False)
    seller_id = Column(Integer, ForeignKey("sellers.id"), nullable=True)
    external_id = Column(String(128), nullable=False)
    product_url = Column(String(512), nullable=False)
    current_price = Column(Float, nullable=False)
    mrp = Column(Float, nullable=True)
    mrp_verified = Column(Boolean, default=True, nullable=False)
    delivery_charge = Column(Float, default=0.0, nullable=False)
    platform_fee = Column(Float, default=0.0, nullable=False)
    delivery_days_min = Column(Integer, default=1, nullable=False)
    delivery_days_max = Column(Integer, default=3, nullable=False)
    in_stock = Column(Boolean, default=True, nullable=False)
    return_policy_days = Column(Integer, default=7, nullable=False)
    warranty_summary = Column(String(255), default="1 Year Manufacturer Warranty", nullable=False)
    data_source_mode = Column(String(32), default="demo", nullable=False)  # live | cached | demo
    last_checked_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    variant = relationship("ProductVariant", back_populates="listings")
    platform = relationship("Platform", back_populates="listings")
    seller = relationship("Seller", back_populates="listings")
    price_history = relationship("PriceHistory", back_populates="listing", cascade="all, delete-orphan")
    offers = relationship("Offer", back_populates="listing", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("variant_id", "platform_id", name="uq_listing_variant_platform"),)


class PriceHistory(Base):
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("product_listings.id", ondelete="CASCADE"), nullable=False)
    price = Column(Float, nullable=False)
    mrp = Column(Float, nullable=True)
    in_stock = Column(Boolean, default=True, nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    source = Column(String(32), default="demo_historical", nullable=False)

    listing = relationship("ProductListing", back_populates="price_history")

    __table_args__ = (Index("ix_price_history_listing_time", "listing_id", "recorded_at"),)


class Offer(Base, TimestampMixin):
    __tablename__ = "offers"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("product_listings.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    offer_type = Column(String(64), nullable=False)  # bank_discount | coupon | exchange | cashback | membership
    bank_name = Column(String(64), nullable=True)
    discount_type = Column(String(32), nullable=False)  # flat | percentage
    discount_value = Column(Float, nullable=False)
    max_discount = Column(Float, nullable=True)
    min_order_value = Column(Float, default=0.0, nullable=False)
    stacking_group = Column(String(64), default="bank", nullable=False)  # offers in same group are mutually exclusive
    is_verified = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    terms_summary = Column(Text, nullable=True)

    listing = relationship("ProductListing", back_populates="offers")
    eligibilities = relationship("OfferEligibility", back_populates="offer", cascade="all, delete-orphan")


class Coupon(Base, TimestampMixin):
    __tablename__ = "coupons"

    id = Column(Integer, primary_key=True, index=True)
    platform_id = Column(Integer, ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False)
    code = Column(String(64), nullable=False, index=True)
    description = Column(String(255), nullable=False)
    discount_amount = Column(Float, nullable=False)
    min_spend = Column(Float, default=0.0, nullable=False)
    is_verified = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)


class OfferEligibility(Base, TimestampMixin):
    __tablename__ = "offer_eligibilities"

    id = Column(Integer, primary_key=True, index=True)
    offer_id = Column(Integer, ForeignKey("offers.id", ondelete="CASCADE"), nullable=False)
    required_card = Column(String(64), nullable=True)
    required_membership = Column(String(64), nullable=True)  # Prime | Flipkart Plus | None
    stackable_with = Column(JSON, default=list)  # list of offer_types allowed to combine

    offer = relationship("Offer", back_populates="eligibilities")


class Review(Base, TimestampMixin):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    platform_code = Column(String(64), nullable=False)
    author_alias = Column(String(120), nullable=False)
    rating = Column(Float, nullable=False)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    verified_purchase = Column(Boolean, default=True, nullable=False)
    helpful_votes = Column(Integer, default=0, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    source_type = Column(String(32), default="platform", server_default="platform", nullable=False)  # platform | smartbuy_user | video | editorial
    language = Column(String(16), default="en", server_default="en", nullable=False)
    verified_interest = Column(Boolean, default=False, server_default="0", nullable=False)
    source_url = Column(String(512), nullable=True)
    is_hidden = Column(Boolean, default=False, server_default="0", nullable=False)
    reported_count = Column(Integer, default=0, server_default="0", nullable=False)

    product = relationship("Product", back_populates="reviews")

    __table_args__ = (Index("ix_review_product", "product_id"),)


class ReviewAnalysis(Base, TimestampMixin):
    __tablename__ = "review_analyses"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), unique=True, nullable=False)
    trust_score = Column(Float, nullable=False)
    sample_size = Column(Integer, nullable=False)
    positive_summary = Column(JSON, default=list)
    negative_summary = Column(JSON, default=list)
    common_complaints = Column(JSON, default=list)
    suspicious_indicators = Column(JSON, default=list)
    limitations_note = Column(Text, nullable=False)
    model_version = Column(String(32), default="nlp-tfidf-v1.0", nullable=False)

    product = relationship("Product", back_populates="review_analysis")


class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    verdict = Column(String(32), nullable=False)  # BUY NOW | WAIT | GOOD DEAL | PRICE UNCERTAIN | INSUFFICIENT DATA
    smartbuy_score = Column(Float, nullable=False)
    deal_authenticity_score = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    evidence = Column(JSON, default=list)
    model_version = Column(String(32), default="hybrid-v1.0", nullable=False)


class PricePrediction(Base, TimestampMixin):
    __tablename__ = "price_predictions"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("product_listings.id", ondelete="CASCADE"), nullable=False)
    forecast_days = Column(Integer, default=14, nullable=False)
    predicted_low = Column(Float, nullable=False)
    predicted_high = Column(Float, nullable=False)
    drop_probability = Column(Float, nullable=False)
    trend = Column(String(32), nullable=False)  # downward | stable | upward | volatile
    confidence = Column(Float, nullable=False)
    baseline_mae = Column(Float, nullable=True)
    model_mae = Column(Float, nullable=True)
    model_version = Column(String(32), default="ts-ewma-v1.0", nullable=False)


class Wishlist(Base, TimestampMixin):
    __tablename__ = "wishlists"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(120), default="My Watchlist", nullable=False)

    user = relationship("User", back_populates="wishlists")
    items = relationship("WishlistItem", back_populates="wishlist", cascade="all, delete-orphan")


class WishlistItem(Base, TimestampMixin):
    __tablename__ = "wishlist_items"

    id = Column(Integer, primary_key=True, index=True)
    wishlist_id = Column(Integer, ForeignKey("wishlists.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(Integer, ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True)
    target_price = Column(Float, nullable=True)
    notes = Column(String(255), nullable=True)

    wishlist = relationship("Wishlist", back_populates="items")

    __table_args__ = (UniqueConstraint("wishlist_id", "product_id", name="uq_wishlist_product"),)


class PriceAlert(Base, TimestampMixin):
    __tablename__ = "price_alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    condition_type = Column(String(64), nullable=False)  # below_target | historical_low | verified_discount | back_in_stock
    target_price = Column(Float, nullable=True)
    channels = Column(JSON, default=lambda: ["in_app"])
    is_active = Column(Boolean, default=True, nullable=False)
    triggered_count = Column(Integer, default=0, nullable=False)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="alerts")


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    channel = Column(String(32), default="in_app", nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    metadata_json = Column(JSON, default=dict)

    user = relationship("User", back_populates="notifications")


class PurchaseRecord(Base, TimestampMixin):
    __tablename__ = "purchase_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    platform_code = Column(String(64), nullable=False)
    purchase_price = Column(Float, nullable=False)
    purchase_date = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    order_ref_masked = Column(String(64), nullable=True)
    notes = Column(String(255), nullable=True)

    user = relationship("User", back_populates="purchases")


class SearchHistory(Base, TimestampMixin):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    query_text = Column(String(500), nullable=False)
    parsed_filters = Column(JSON, default=dict)
    result_count = Column(Integer, default=0, nullable=False)

    user = relationship("User", back_populates="searches")


class ShoppingSession(Base, TimestampMixin):
    __tablename__ = "shopping_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    session_token = Column(String(128), unique=True, nullable=False)
    messages = Column(JSON, default=list)

    user = relationship("User", back_populates="sessions")


class SaleEvent(Base, TimestampMixin):
    __tablename__ = "sale_events"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(180), nullable=False)
    platform_code = Column(String(64), nullable=False)
    typical_month = Column(String(64), nullable=False)
    verified_start_date = Column(DateTime(timezone=True), nullable=True)
    verified_end_date = Column(DateTime(timezone=True), nullable=True)
    is_date_verified = Column(Boolean, default=False, nullable=False)
    focus_categories = Column(JSON, default=list)
    historical_trend_note = Column(Text, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(Integer, nullable=True)
    action = Column(String(120), nullable=False)
    resource_type = Column(String(80), nullable=False)
    resource_id = Column(String(80), nullable=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ProductVideo(Base, TimestampMixin):
    __tablename__ = "product_videos"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    creator = Column(String(140), nullable=False)
    source = Column(String(64), default="YouTube", nullable=False)
    video_type = Column(String(64), default="expert_review", nullable=False)  # expert_review | unboxing | comparison | long_term | buying_guide
    video_url = Column(String(512), nullable=False)
    duration = Column(String(32), default="10:30", nullable=False)
    language = Column(String(16), default="en", nullable=False)
    is_verified_source = Column(Boolean, default=True, nullable=False)
    youtube_video_id = Column(String(32), nullable=True)
    thumbnail_url = Column(String(512), nullable=True)
    view_count = Column(Integer, default=0, server_default="0", nullable=False)
    published_at = Column(String(64), nullable=True)
    is_pinned = Column(Boolean, default=False, server_default="0", nullable=False)
    is_hidden = Column(Boolean, default=False, server_default="0", nullable=False)
    is_sponsored = Column(Boolean, default=False, server_default="0", nullable=False)
    ai_summary = Column(Text, nullable=True)
    transcript_source_url = Column(String(512), nullable=True)


class SavedComparison(Base, TimestampMixin):
    __tablename__ = "saved_comparisons"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(180), nullable=False)
    product_ids = Column(JSON, default=list, nullable=False)
    notes = Column(String(255), nullable=True)


class RecentlyViewed(Base):
    __tablename__ = "recently_viewed"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    viewed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_recent_user_product"),)


class SystemSetting(Base, TimestampMixin):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(120), unique=True, nullable=False, index=True)
    value_json = Column(JSON, default=dict, nullable=False)
    updated_by = Column(Integer, nullable=True)


class AIConversation(Base, TimestampMixin):
    __tablename__ = "ai_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    session_token = Column(String(128), unique=True, nullable=False)
    title = Column(String(200), default="Shopping Assistant Chat", nullable=False)


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(32), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    tools_used = Column(JSON, default=list)
    evidence = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(128), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


# --- Version 2.0 Extended Schema ---
class CategorySpecSchema(Base, TimestampMixin):
    __tablename__ = "category_spec_schemas"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False, index=True)
    field_key = Column(String(80), nullable=False)
    label = Column(String(120), nullable=False)
    field_type = Column(String(32), default="select", nullable=False)  # select | range | boolean | text
    unit = Column(String(32), nullable=True)
    options_json = Column(JSON, default=list)
    is_filterable = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)


class SavedSearch(Base, TimestampMixin):
    __tablename__ = "saved_searches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(160), nullable=False)
    query_text = Column(String(500), nullable=False)
    filters_json = Column(JSON, default=dict)


class ProductIdentifier(Base, TimestampMixin):
    __tablename__ = "product_identifiers"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    variant_id = Column(Integer, ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True)
    gtin = Column(String(64), nullable=True, index=True)
    ean = Column(String(64), nullable=True, index=True)
    upc = Column(String(64), nullable=True, index=True)
    model_number = Column(String(120), nullable=True, index=True)
    asin = Column(String(64), nullable=True, index=True)
    platform_code = Column(String(64), nullable=True)
    platform_sku = Column(String(128), nullable=True)


class ProductMatch(Base, TimestampMixin):
    __tablename__ = "product_matches"

    id = Column(Integer, primary_key=True, index=True)
    source_product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    candidate_product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    matched_on = Column(String(120), nullable=False)  # gtin | brand_model | admin_manual
    confidence = Column(Float, default=0.85, nullable=False)
    status = Column(String(32), default="pending", nullable=False)  # pending | approved | rejected
    reviewed_by = Column(Integer, nullable=True)


class ProductImage(Base, TimestampMixin):
    __tablename__ = "product_images"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    image_url = Column(String(512), nullable=False)
    image_type = Column(String(32), default="primary", nullable=False)
    visual_signature = Column(String(128), nullable=True)
    tags_json = Column(JSON, default=list)
    source = Column(String(128), default="Demo Catalog", nullable=False)


class LanguageConfig(Base, TimestampMixin):
    __tablename__ = "languages"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(16), unique=True, nullable=False, index=True)
    name = Column(String(64), nullable=False)
    native_name = Column(String(64), nullable=False)
    is_rtl = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    coverage_pct = Column(Integer, default=100, nullable=False)


class TranslationCache(Base, TimestampMixin):
    __tablename__ = "translations"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(64), nullable=False, index=True)  # product | review | ai_explanation | text
    entity_id = Column(String(64), nullable=False, index=True)
    field_name = Column(String(64), nullable=False)
    language = Column(String(16), nullable=False, index=True)
    translated_text = Column(Text, nullable=False)
    is_machine_translated = Column(Boolean, default=True, nullable=False)
    source_text_hash = Column(String(64), nullable=False)
    reviewed_by_human = Column(Boolean, default=False, nullable=False)


class AIModeConfig(Base, TimestampMixin):
    __tablename__ = "ai_modes"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(80), nullable=False)
    description = Column(String(255), nullable=False)
    system_prompt = Column(Text, nullable=False)
    response_format = Column(String(64), nullable=False)
    enabled_tools = Column(JSON, default=list)
    is_active = Column(Boolean, default=True, nullable=False)


class BlockedChannel(Base, TimestampMixin):
    __tablename__ = "blocked_channels"

    id = Column(Integer, primary_key=True, index=True)
    channel_name = Column(String(160), unique=True, nullable=False)
    platform = Column(String(32), default="YouTube", nullable=False)
    reason = Column(String(255), nullable=True)
    blocked_by = Column(Integer, nullable=True)


class ReviewVote(Base, TimestampMixin):
    __tablename__ = "review_votes"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vote_type = Column(String(16), default="helpful", nullable=False)  # helpful | not_helpful

    __table_args__ = (UniqueConstraint("review_id", "user_id", name="uq_review_vote_user"),)


class ReviewReport(Base, TimestampMixin):
    __tablename__ = "review_reports"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    reporter_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reason = Column(String(255), nullable=False)
    status = Column(String(32), default="open", nullable=False)


class PlatformFeedback(Base, TimestampMixin):
    __tablename__ = "platform_feedback"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    ticket_code = Column(String(32), unique=True, nullable=False, index=True)
    feedback_type = Column(String(48), nullable=False)  # rating | wrong_price | wrong_match | product_suggestion | bug
    rating = Column(Integer, nullable=True)
    subject = Column(String(180), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(32), default="open", nullable=False)  # open | in_review | resolved
    admin_note = Column(String(255), nullable=True)


class DataReport(Base, TimestampMixin):
    __tablename__ = "data_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    entity_type = Column(String(32), nullable=False)  # price | spec | review | contact
    entity_id = Column(String(64), nullable=False)
    product_id = Column(Integer, nullable=True)
    reason = Column(String(255), nullable=False)
    details = Column(Text, nullable=True)
    status = Column(String(32), default="open", nullable=False)


class SupportContact(Base, TimestampMixin):
    __tablename__ = "support_contacts"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(32), nullable=False)  # brand | platform | seller | national_helpline
    entity_name = Column(String(120), nullable=False)
    entity_slug = Column(String(120), nullable=False, index=True)
    channel_type = Column(String(32), nullable=False)  # phone | toll_free | email | website | whatsapp | social | grievance
    value = Column(String(255), nullable=False)
    working_hours = Column(String(120), nullable=True)
    source_url = Column(String(512), nullable=False)
    data_status = Column(String(32), default="MANUALLY VERIFIED", nullable=False)
    last_verified_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    stale_reports = Column(Integer, default=0, nullable=False)


class ServiceCenter(Base, TimestampMixin):
    __tablename__ = "service_centers"

    id = Column(Integer, primary_key=True, index=True)
    brand_name = Column(String(120), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    state = Column(String(80), nullable=False)
    address = Column(String(255), nullable=False)
    locator_url = Column(String(512), nullable=False)
    source_url = Column(String(512), nullable=False)
    data_status = Column(String(32), default="MANUALLY VERIFIED", nullable=False)
    last_verified_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SupportPolicy(Base, TimestampMixin):
    __tablename__ = "support_policies"

    id = Column(Integer, primary_key=True, index=True)
    entity_slug = Column(String(120), unique=True, nullable=False, index=True)
    entity_name = Column(String(120), nullable=False)
    warranty_check_url = Column(String(512), nullable=True)
    return_policy_summary = Column(Text, nullable=False)
    replacement_steps = Column(Text, nullable=False)
    cancellation_steps = Column(Text, nullable=False)
    grievance_officer_name = Column(String(140), nullable=True)
    grievance_url = Column(String(512), nullable=True)
    nch_url = Column(String(512), default="https://consumerhelpline.gov.in/", nullable=False)
    source_url = Column(String(512), nullable=False)
    data_status = Column(String(32), default="MANUALLY VERIFIED", nullable=False)
    last_verified_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class OutboundClick(Base):
    __tablename__ = "outbound_clicks"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("product_listings.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, nullable=False, index=True)
    platform_code = Column(String(64), nullable=False)
    user_id_hash = Column(String(64), nullable=True)
    referrer_page = Column(String(120), default="product_detail", nullable=False)
    clicked_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ScanSession(Base, TimestampMixin):
    __tablename__ = "scan_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    session_token = Column(String(64), unique=True, nullable=False, index=True)
    input_mode = Column(String(32), nullable=False)  # barcode | ocr | vision | camera_frame
    detected_barcode = Column(String(64), nullable=True)
    ocr_text = Column(String(500), nullable=True)
    save_scan_opt_in = Column(Boolean, default=False, nullable=False)
    image_stored = Column(Boolean, default=False, nullable=False)
    image_preview_b64 = Column(Text, nullable=True)


class ScanResult(Base, TimestampMixin):
    __tablename__ = "scan_results"

    id = Column(Integer, primary_key=True, index=True)
    scan_session_id = Column(Integer, ForeignKey("scan_sessions.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    candidate_label = Column(String(200), nullable=False)
    confidence = Column(Float, nullable=False)
    method_used = Column(String(32), nullable=False)
    confirmed_by_user = Column(Boolean, default=False, nullable=False)


class VoiceCommandLog(Base):
    __tablename__ = "voice_command_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    command_type = Column(String(64), nullable=False)
    language = Column(String(16), default="en", nullable=False)
    transcript = Column(Text, nullable=True)  # NULL unless explicit opt-in consent
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    session_key = Column(String(64), nullable=True)
    consent_type = Column(String(32), nullable=False)  # camera | microphone | location | scan_history | voice_history | cookies | dpdp
    granted = Column(Boolean, nullable=False)
    policy_version = Column(String(16), default="2.0", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class UncataloguedProductRequest(Base, TimestampMixin):
    __tablename__ = "uncatalogued_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    detected_name = Column(String(255), nullable=False)
    barcode = Column(String(64), nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String(32), default="pending", nullable=False)
