import secrets
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session, joinedload

from app.ai.price_engine import (
    DealDetectionService,
    OfferStackingService,
    PriceAnalysisService,
    PriceForecastService,
)
from app.ai.review_intelligence import ReviewAnalysisService
from app.ai.scoring_and_risk import (
    BudgetOptimizationService,
    ShoppingAssistantService,
    SmartBuyScoringService,
    TotalCostOfOwnershipService,
)
from app.core.database import get_db
from app.middleware.auth import ai_rate_limiter, get_current_user, get_optional_user
from app.models.models import AIConversation, AIMessage, AIModeConfig, Product, ProductListing, ProductVariant, SaleEvent, User
from app.schemas.schemas import (
    AssistantChatRequest,
    BudgetOptimizeRequest,
    OfferStackRequest,
    SmartBuyScoreRequest,
    TCORequest,
)

router = APIRouter(tags=["AI & Price Intelligence"])

price_svc = PriceAnalysisService()
forecast_svc = PriceForecastService()
deal_svc = DealDetectionService()
offer_svc = OfferStackingService()
review_svc = ReviewAnalysisService()
score_svc = SmartBuyScoringService()
tco_svc = TotalCostOfOwnershipService()
budget_svc = BudgetOptimizationService()
assistant_svc = ShoppingAssistantService()


@router.get("/prices/{listing_id}/history")
def get_listing_price_history(listing_id: int, db: Session = Depends(get_db)):
    listing = (
        db.query(ProductListing)
        .options(joinedload(ProductListing.price_history), joinedload(ProductListing.platform))
        .filter(ProductListing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    bw = price_svc.analyze_history(listing.current_price, listing.price_history)
    fc = forecast_svc.forecast(listing.price_history)
    series = [
        {"date": h.recorded_at.strftime("%Y-%m-%d"), "price": h.price, "source": h.source}
        for h in sorted(listing.price_history, key=lambda x: x.recorded_at)
    ]
    return {"listing_id": listing_id, "platform": listing.platform.name, "history": series, "analysis": bw, "forecast": fc}


@router.post("/offers/stack")
def calculate_offer_stack(payload: OfferStackRequest, db: Session = Depends(get_db)):
    listing = (
        db.query(ProductListing)
        .options(joinedload(ProductListing.offers))
        .filter(ProductListing.id == payload.listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return offer_svc.calculate(
        listing,
        user_cards=payload.user_cards,
        memberships=payload.memberships,
        has_exchange=payload.has_exchange,
        exchange_value=payload.exchange_value,
        coupon_code=payload.coupon_code,
    )


@router.get("/offers/authenticity/{listing_id}")
def check_deal_authenticity(listing_id: int, db: Session = Depends(get_db)):
    listing = (
        db.query(ProductListing)
        .options(joinedload(ProductListing.price_history), joinedload(ProductListing.offers))
        .filter(ProductListing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return deal_svc.evaluate(listing, listing.price_history)


@router.get("/reviews/{product_id}/intelligence")
def get_review_intelligence(product_id: int, db: Session = Depends(get_db)):
    prod = db.query(Product).options(joinedload(Product.reviews)).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return review_svc.analyze(prod.reviews)


@router.post("/ai/smartbuy-score")
def compute_custom_score(payload: SmartBuyScoreRequest, db: Session = Depends(get_db)):
    p = (
        db.query(Product)
        .options(
            joinedload(Product.brand),
            joinedload(Product.reviews),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.price_history),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.seller),
        )
        .filter(Product.id == payload.product_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    listings = [l for v in p.variants for l in v.listings]
    best = min(listings, key=lambda l: l.current_price) if listings else None
    bw = price_svc.analyze_history(best.current_price, best.price_history) if best else {}
    rev = review_svc.analyze(p.reviews)
    return score_svc.compute(
        p,
        best,
        bw.get("stats", {}).get("90d", {}).get("avg"),
        rev["trust_score"],
        profile=payload.profile,
        custom_weights=payload.custom_weights,
    )


@router.post("/ai/tco")
def estimate_tco(payload: TCORequest, db: Session = Depends(get_db)):
    p = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.variants).joinedload(ProductVariant.listings))
        .filter(Product.id == payload.product_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    listings = [l for v in p.variants for l in v.listings]
    best_price = min((l.current_price for l in listings), default=50000.0)
    return tco_svc.estimate(
        p,
        purchase_price=best_price,
        ownership_years=payload.ownership_years,
        include_extended_warranty=payload.include_extended_warranty,
        daily_usage_hours=payload.daily_usage_hours,
        electricity_rate_inr_kwh=payload.electricity_rate_inr_kwh,
    )


@router.post("/budget/optimize")
def optimize_budget(payload: BudgetOptimizeRequest, db: Session = Depends(get_db)):
    items = [i.model_dump() for i in payload.items]
    return budget_svc.optimize(
        db,
        total_budget_inr=payload.total_budget_inr,
        items=items,
        prompt=payload.prompt,
        allow_stretch_pct=payload.allow_stretch_pct,
    )


@router.get("/ai/modes")
def list_ai_modes(db: Session = Depends(get_db)):
    rows = db.query(AIModeConfig).filter(AIModeConfig.is_active == True).order_by(AIModeConfig.id).all()
    return {
        "modes": [
            {
                "slug": m.slug,
                "name": m.name,
                "description": m.description,
                "response_format": m.response_format,
                "enabled_tools": m.enabled_tools,
            }
            for m in rows
        ]
    }


@router.post("/ai/chat")
def chat_assistant_v2(
    payload: AssistantChatRequest,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return chat_assistant(payload=payload, request=request, user=user, db=db)


@router.post("/ai/assistant")
def chat_assistant(
    payload: AssistantChatRequest,
    request: Request = None,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if request is not None:
        client_ip = request.client.host if request.client else "unknown"
        ai_rate_limiter.check(f"ai:{client_ip}")
    lang = payload.language or (user.preferred_language if user else "en")
    result = assistant_svc.respond(
        db,
        message=payload.message,
        language=lang,
        product_id=payload.product_id,
        mode=payload.mode,
        product_ids=payload.product_ids,
    )

    sess_tok = payload.session_token or secrets.token_hex(12)
    if payload.save_history:
        conv = db.query(AIConversation).filter(AIConversation.session_token == sess_tok).first()
        if not conv:
            conv = AIConversation(
                user_id=user.id if user else None,
                session_token=sess_tok,
                title=f"[{payload.mode}] {payload.message[:50]}",
            )
            db.add(conv)
            db.flush()
        db.add(AIMessage(conversation_id=conv.id, role="user", content=payload.message))
        db.add(
            AIMessage(
                conversation_id=conv.id,
                role="assistant",
                content=result["reply"],
                tools_used=result.get("tools_used", []),
                evidence=result.get("evidence", []),
            )
        )
        db.commit()
    return {**result, "session_token": sess_tok}


@router.get("/ai/conversations")
def list_ai_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(AIConversation).filter(AIConversation.user_id == user.id).order_by(AIConversation.updated_at.desc()).limit(20).all()
    return {"conversations": [{"id": c.id, "title": c.title, "session_token": c.session_token, "created_at": c.created_at.isoformat()} for c in convs]}


@router.delete("/ai/conversations/{session_token}")
def delete_ai_conversation(session_token: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(AIConversation).filter(AIConversation.session_token == session_token, AIConversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return {"status": "deleted"}


@router.get("/events/sales")
def list_sale_events(db: Session = Depends(get_db)):
    events = db.query(SaleEvent).order_by(SaleEvent.id).all()
    return [
        {
            "id": e.id,
            "name": e.name,
            "platform_code": e.platform_code,
            "typical_month": e.typical_month,
            "verified_start_date": e.verified_start_date.isoformat() if e.verified_start_date else None,
            "verified_end_date": e.verified_end_date.isoformat() if e.verified_end_date else None,
            "is_date_verified": e.is_date_verified,
            "focus_categories": e.focus_categories,
            "historical_trend_note": e.historical_trend_note,
        }
        for e in events
    ]
