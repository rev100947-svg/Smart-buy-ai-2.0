from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth & Users ---
class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    preferred_language: str = Field(default="en", pattern="^(en|hi|te|ta|kn|ml|mr|bn|gu|pa|or|ur)$")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|hi|te|ta|kn|ml|mr|bn|gu|pa|or|ur)$")
    persona: Optional[str] = None
    preferred_cards: Optional[List[str]] = None
    preferred_platforms: Optional[List[str]] = None
    score_weights: Optional[Dict[str, float]] = None
    notification_prefs: Optional[Dict[str, bool]] = None
    telegram_chat_id: Optional[str] = None
    default_ai_mode: Optional[str] = None
    voice_enabled: Optional[bool] = None
    voice_speed: Optional[float] = Field(default=None, ge=0.6, le=2.0)


# --- Search ---
class SmartSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    category: Optional[str] = None
    brand: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    profile: Optional[str] = "balanced"  # budget | performance | quality | fast_delivery | long_term_value
    limit: int = Field(default=20, ge=1, le=50)
    offset: int = Field(default=0, ge=0)


# --- Offer Stacker ---
class OfferStackRequest(BaseModel):
    listing_id: int
    user_cards: List[str] = Field(default_factory=list)
    memberships: List[str] = Field(default_factory=list)
    has_exchange: bool = False
    exchange_value: float = 0.0
    coupon_code: Optional[str] = None


# --- SmartBuy Score Customization ---
class SmartBuyScoreRequest(BaseModel):
    product_id: int
    profile: str = "balanced"
    custom_weights: Optional[Dict[str, float]] = None


# --- TCO ---
class TCORequest(BaseModel):
    product_id: int
    ownership_years: int = Field(default=3, ge=1, le=10)
    include_extended_warranty: bool = True
    daily_usage_hours: float = Field(default=6.0, ge=0.5, le=24.0)
    electricity_rate_inr_kwh: float = Field(default=7.5, ge=1.0, le=25.0)


# --- Budget Optimizer ---
class BudgetItemReq(BaseModel):
    category: str
    priority: str = "balanced"  # essential | performance | value
    keywords: Optional[str] = None


class BudgetOptimizeRequest(BaseModel):
    total_budget_inr: float = Field(..., gt=500)
    allow_stretch_pct: float = Field(default=0.0, ge=0.0, le=20.0)
    prompt: Optional[str] = None
    items: List[BudgetItemReq] = Field(default_factory=list)


# --- AI Assistant ---
class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    session_token: Optional[str] = None
    language: str = Field(default="en", pattern="^(en|hi|te|ta|kn|ml|mr|bn|gu|pa|or|ur)$")
    mode: str = Field(default="quick")
    product_id: Optional[int] = None
    product_ids: Optional[List[int]] = None
    save_history: bool = True


# --- Wishlist & Alerts & Purchases ---
class WishlistAddRequest(BaseModel):
    product_id: int
    variant_id: Optional[int] = None
    target_price: Optional[float] = None
    notes: Optional[str] = None


class PriceAlertCreate(BaseModel):
    product_id: int
    condition_type: str = Field(
        default="below_target",
        pattern="^(below_target|percentage_drop|historical_low|verified_discount|back_in_stock|seller_reliability|better_alternative)$",
    )
    target_price: Optional[float] = None
    drop_percentage: Optional[float] = Field(default=None, ge=1, le=90)
    channels: List[str] = Field(default_factory=lambda: ["in_app"])


class PriceAlertUpdate(BaseModel):
    is_active: Optional[bool] = None
    target_price: Optional[float] = None
    channels: Optional[List[str]] = None


class PurchaseCreate(BaseModel):
    product_id: int
    platform_code: str
    purchase_price: float = Field(..., gt=0)
    purchase_date: Optional[datetime] = None
    order_ref_masked: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = Field(default=None, max_length=255)
