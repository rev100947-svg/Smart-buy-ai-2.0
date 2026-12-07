import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.ai.price_engine import DealDetectionService, PriceAnalysisService, PriceForecastService
from app.ai.product_search import ProductSearchService
from app.ai.review_intelligence import ReviewAnalysisService
from app.ai.scoring_and_risk import PurchaseRiskService, SmartBuyScoringService, TotalCostOfOwnershipService
from app.core.cache import cache
from app.core.database import get_db
from app.middleware.auth import get_current_user, get_optional_user
from app.models.models import (
    Category,
    CategorySpecSchema,
    Platform,
    Product,
    ProductListing,
    ProductVariant,
    ProductVideo,
    RecentlyViewed,
    SaleEvent,
    SavedComparison,
    SavedSearch,
    SearchHistory,
    SystemSetting,
    User,
)
from app.schemas.schemas import SmartSearchRequest

router = APIRouter(tags=["Products & Search"])

search_svc = ProductSearchService()
price_svc = PriceAnalysisService()
forecast_svc = PriceForecastService()
deal_svc = DealDetectionService()
review_svc = ReviewAnalysisService()
score_svc = SmartBuyScoringService()
tco_svc = TotalCostOfOwnershipService()
risk_svc = PurchaseRiskService()


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(Category).order_by(Category.name).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "slug": c.slug,
            "parent_id": c.parent_id,
            "description": c.description,
        }
        for c in cats
    ]


@router.get("/categories/{category_ref}/filters")
def get_category_filters(category_ref: str, db: Session = Depends(get_db)):
    if category_ref.isdigit():
        cat = db.query(Category).filter(Category.id == int(category_ref)).first()
    else:
        cat = db.query(Category).filter(Category.slug == category_ref.lower()).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    schemas = (
        db.query(CategorySpecSchema)
        .filter(CategorySpecSchema.category_id == cat.id, CategorySpecSchema.is_filterable == True)
        .order_by(CategorySpecSchema.sort_order)
        .all()
    )
    return {
        "category": {"id": cat.id, "name": cat.name, "slug": cat.slug},
        "universal_filters": {
            "sort_options": [
                {"id": "score_desc", "label": "SmartBuy Score"},
                {"id": "price_asc", "label": "Price: Low to High"},
                {"id": "price_desc", "label": "Price: High to Low"},
                {"id": "rating_desc", "label": "Highest Rating"},
                {"id": "biggest_drop", "label": "Biggest Verified Drop"},
                {"id": "best_value", "label": "Best Value"},
                {"id": "newest", "label": "Newest Launches"},
            ],
            "platforms": [p.name for p in db.query(Platform).filter(Platform.is_active == True).all()],
        },
        "spec_filters": [
            {
                "field_key": s.field_key,
                "label": s.label,
                "field_type": s.field_type,
                "unit": s.unit,
                "options": s.options_json or [],
            }
            for s in schemas
        ],
    }


def _data_status_label(mode: Optional[str]) -> str:
    mapping = {
        "live": "LIVE VERIFIED",
        "partner": "PARTNER DATA",
        "manual": "MANUALLY VERIFIED",
        "estimated": "ESTIMATED",
    }
    return mapping.get((mode or "demo").lower(), "DEMO DATA")


def _get_admin_weights(db: Session) -> Optional[dict]:
    setting = db.query(SystemSetting).filter(SystemSetting.key == "smartbuy_weights").first()
    return setting.value_json if setting and isinstance(setting.value_json, dict) else None


@router.get("/products")
def list_products(
    request: Request,
    category: Optional[str] = None,
    brand: Optional[str] = None,
    platform: Optional[str] = None,
    q_text: Optional[str] = Query(default=None, alias="q"),
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_rating: Optional[float] = None,
    min_score: Optional[float] = None,
    in_stock: Optional[bool] = None,
    max_delivery_days: Optional[int] = None,
    min_warranty_months: Optional[int] = None,
    min_return_days: Optional[int] = None,
    verified_only: Optional[bool] = None,
    has_bank_offer: Optional[bool] = None,
    recent_drop: Optional[bool] = None,
    spec_filters: Optional[str] = None,
    sort_by: str = Query(default="score_desc", pattern="^(relevance|score_desc|price_asc|price_desc|rating_desc|biggest_drop|newest|best_value)$"),
    sort: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=30, ge=1, le=60),
    offset: Optional[int] = Query(default=None, ge=0),
    db: Session = Depends(get_db),
):
    eff_sort = sort or sort_by
    eff_offset = offset if offset is not None else (page - 1) * limit

    # Collect filters[spec_key] or JSON spec_filters
    parsed_spec_filters: Dict[str, str] = {}
    if spec_filters:
        try:
            loaded = json.loads(spec_filters)
            if isinstance(loaded, dict):
                parsed_spec_filters.update({str(k): str(v) for k, v in loaded.items() if v})
        except Exception:
            pass
    for k, v in request.query_params.items():
        if k.startswith("filters[") and k.endswith("]") and v:
            parsed_spec_filters[k[8:-1]] = v

    q = (
        db.query(Product)
        .options(
            joinedload(Product.brand),
            joinedload(Product.category),
            joinedload(Product.specifications),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.price_history),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.offers),
            joinedload(Product.reviews),
        )
        .filter(Product.is_deleted == False)
    )
    if category:
        q = q.join(Category).filter(Category.slug == category.lower())
    if brand:
        q = q.filter(Product.brand.has(name=brand))

    all_prods = q.all()
    admin_weights = _get_admin_weights(db)
    items = []
    for p in all_prods:
        listings = [l for v in p.variants for l in v.listings]
        if platform:
            listings_matching = [l for l in listings if l.platform and (l.platform.code == platform.lower() or l.platform.name.lower() == platform.lower())]
            if not listings_matching:
                continue
        else:
            listings_matching = listings

        best = min(listings_matching, key=lambda l: l.current_price) if listings_matching else None
        if not best:
            continue
        if min_price is not None and best.current_price < min_price:
            continue
        if max_price is not None and best.current_price > max_price:
            continue
        if in_stock and not any(l.in_stock for l in listings_matching):
            continue
        if max_delivery_days is not None and best.delivery_days_max > max_delivery_days:
            continue
        if min_warranty_months is not None and p.warranty_months < min_warranty_months:
            continue
        if min_return_days is not None and best.return_policy_days < min_return_days:
            continue
        if verified_only and best.data_source_mode not in ("live", "partner", "manual"):
            continue
        if has_bank_offer and not any(o.offer_type == "bank_discount" for l in listings_matching for o in l.offers):
            continue
        if q_text:
            text_blob = f"{p.name} {p.brand.name} {p.category.name} {p.short_description} {p.model_number}".lower()
            if q_text.lower() not in text_blob:
                continue
        if parsed_spec_filters:
            spec_blob = (
                " ".join(f"{s.spec_key}:{s.spec_value}" for s in p.specifications).lower()
                + " "
                + " ".join(f"{v.variant_name}" for v in p.variants).lower()
                + " "
                + p.name.lower()
            )
            if not all(str(val).lower().replace("gb", "") in spec_blob for val in parsed_spec_filters.values()):
                continue

        bw = price_svc.analyze_history(best.current_price, best.price_history)
        pct_vs_avg = bw.get("pct_vs_90d_avg") or 0.0
        if recent_drop and pct_vs_avg >= -3.0:
            continue

        avg_rating = round(sum(r.rating for r in p.reviews) / len(p.reviews), 2) if p.reviews else 4.2
        if min_rating is not None and avg_rating < min_rating:
            continue

        rev = review_svc.analyze(p.reviews)
        sb = score_svc.compute(
            p,
            best,
            bw.get("stats", {}).get("90d", {}).get("avg"),
            rev["trust_score"],
            custom_weights=admin_weights,
        )
        if min_score is not None and (sb["overall_score"] or 0) < min_score:
            continue

        discount_pct = round(((best.mrp - best.current_price) / best.mrp) * 100, 1) if best.mrp and best.mrp > best.current_price else 0.0
        items.append(
            {
                "id": p.id,
                "name": p.name,
                "slug": p.slug,
                "model_number": p.model_number,
                "brand": p.brand.name,
                "category": p.category.name,
                "category_slug": p.category.slug,
                "image_url": p.image_url,
                "short_description": p.short_description,
                "lowest_price": best.current_price,
                "mrp": best.mrp,
                "discount_pct": discount_pct,
                "pct_vs_90d_avg": pct_vs_avg,
                "best_platform": best.platform.name,
                "rating": avg_rating,
                "warranty_months": p.warranty_months,
                "verdict": bw["verdict"],
                "smartbuy_score": sb["overall_score"],
                "review_trust_score": rev["trust_score"],
                "data_source_mode": best.data_source_mode,
                "data_status": _data_status_label(best.data_source_mode),
            }
        )

    if eff_sort == "price_asc":
        items.sort(key=lambda x: x["lowest_price"] or 1e12)
    elif eff_sort == "price_desc":
        items.sort(key=lambda x: x["lowest_price"] or 0, reverse=True)
    elif eff_sort == "rating_desc":
        items.sort(key=lambda x: x["rating"] or 0, reverse=True)
    elif eff_sort == "biggest_drop":
        items.sort(key=lambda x: -(x["pct_vs_90d_avg"] or 0), reverse=True)
    elif eff_sort == "best_value":
        items.sort(key=lambda x: (x["smartbuy_score"] or 0) + (x["discount_pct"] or 0) * 0.4, reverse=True)
    elif eff_sort == "newest":
        items.sort(key=lambda x: x["id"], reverse=True)
    else:
        items.sort(key=lambda x: x["smartbuy_score"] or 0, reverse=True)

    paged = items[eff_offset : eff_offset + limit]
    return {"items": paged, "count": len(paged), "total": len(items), "page": page, "limit": limit}


@router.get("/search/autocomplete")
def search_autocomplete(q: str = Query(..., min_length=1, max_length=120), db: Session = Depends(get_db)):
    like = f"%{q.strip()}%"
    prods = db.query(Product).filter(Product.is_deleted == False, Product.name.ilike(like)).limit(6).all()
    cats = db.query(Category).filter(Category.name.ilike(like)).limit(3).all()
    return {
        "suggestions": [
            {"type": "product", "id": p.id, "label": p.name} for p in prods
        ] + [
            {"type": "category", "slug": c.slug, "label": c.name} for c in cats
        ]
    }


@router.post("/search/natural-language")
def natural_language_search(
    payload: SmartSearchRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return smart_search(payload=payload, user=user, db=db)


class SavedSearchCreate(BaseModel):
    name: str
    query_text: str
    filters_json: Dict[str, Any] = {}


@router.get("/searches/saved")
def list_saved_searches(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SavedSearch).filter(SavedSearch.user_id == user.id).order_by(SavedSearch.created_at.desc()).all()
    return {"saved_searches": [{"id": r.id, "name": r.name, "query_text": r.query_text, "filters": r.filters_json, "created_at": r.created_at.isoformat()} for r in rows]}


@router.post("/searches/saved", status_code=201)
def create_saved_search(payload: SavedSearchCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ss = SavedSearch(user_id=user.id, name=payload.name.strip(), query_text=payload.query_text.strip(), filters_json=payload.filters_json)
    db.add(ss)
    db.commit()
    db.refresh(ss)
    return {"id": ss.id, "status": "saved"}


@router.delete("/searches/saved/{search_id}")
def delete_saved_search(search_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(SavedSearch).filter(SavedSearch.id == search_id, SavedSearch.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Saved search not found")
    db.delete(row)
    db.commit()
    return {"status": "deleted"}


@router.get("/search/history")
def list_search_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SearchHistory).filter(SearchHistory.user_id == user.id).order_by(SearchHistory.created_at.desc()).limit(15).all()
    return {"history": [{"id": r.id, "query": r.query_text, "filters": r.parsed_filters, "result_count": r.result_count, "created_at": r.created_at.isoformat()} for r in rows]}


@router.post("/search")
def smart_search(
    payload: SmartSearchRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    cache_key = f"search:{payload.query.lower()}:{payload.category}:{payload.brand}:{payload.min_price}:{payload.max_price}:{payload.limit}:{payload.offset}"
    cached = cache.get(cache_key)
    if cached:
        return {**cached, "cached": True}

    results, meta = search_svc.search(
        db,
        query=payload.query,
        category=payload.category,
        brand=payload.brand,
        min_price=payload.min_price,
        max_price=payload.max_price,
        limit=payload.limit,
        offset=payload.offset,
    )
    if user:
        db.add(
            SearchHistory(
                user_id=user.id,
                query_text=payload.query,
                parsed_filters=meta.get("effective_filters", {}),
                result_count=len(results),
            )
        )
        db.commit()

    response = {"results": results, "meta": meta, "cached": False}
    cache.set(cache_key, response, ttl_seconds=120)
    return response


@router.get("/products/{product_id}")
def get_product_detail(
    product_id: int,
    profile: str = "balanced",
    db: Session = Depends(get_db),
):
    p = (
        db.query(Product)
        .options(
            joinedload(Product.brand),
            joinedload(Product.category),
            joinedload(Product.specifications),
            joinedload(Product.reviews),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.seller),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.offers),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.price_history),
        )
        .filter(Product.id == product_id, Product.is_deleted == False)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")

    listings = [l for v in p.variants for l in v.listings]
    listings_sorted = sorted(listings, key=lambda l: l.current_price)
    best = listings_sorted[0] if listings_sorted else None

    upcoming_sales = db.query(SaleEvent).all()
    buy_wait = (
        price_svc.analyze_history(
            best.current_price,
            best.price_history,
            upcoming_sales=upcoming_sales,
            newer_model_announced=p.newer_model_announced,
            newer_model_name=p.newer_model_name,
        )
        if best
        else {"verdict": "INSUFFICIENT DATA", "evidence": []}
    )
    forecast = forecast_svc.forecast(best.price_history) if best else {"status": "insufficient_data"}
    deal = deal_svc.evaluate(best, best.price_history) if best else {"authenticity_score": 50.0, "findings": []}
    review_intel = review_svc.analyze(p.reviews)
    smartbuy = score_svc.compute(
        p,
        best,
        buy_wait.get("stats", {}).get("90d", {}).get("avg"),
        review_intel["trust_score"],
        profile=profile,
    )
    tco = tco_svc.estimate(p, best.current_price) if best else None

    # Alternatives in same category
    alt_rows = (
        db.query(Product)
        .options(joinedload(Product.brand), joinedload(Product.variants).joinedload(ProductVariant.listings))
        .filter(Product.category_id == p.category_id, Product.id != p.id, Product.is_deleted == False)
        .limit(3)
        .all()
    )
    alternatives = []
    for ap in alt_rows:
        ap_listings = [l for v in ap.variants for l in v.listings]
        ap_best = min(ap_listings, key=lambda l: l.current_price) if ap_listings else None
        alternatives.append(
            {
                "id": ap.id,
                "name": ap.name,
                "brand": ap.brand.name,
                "image_url": ap.image_url,
                "lowest_price": ap_best.current_price if ap_best else None,
            }
        )

    regret_risk = risk_svc.assess(p, best, buy_wait, review_intel, alternatives)

    formatted_listings = []
    for l in listings_sorted:
        l_deal = deal_svc.evaluate(l, l.price_history)
        formatted_listings.append(
            {
                "listing_id": l.id,
                "platform_code": l.platform.code,
                "platform_name": l.platform.name,
                "product_url": l.product_url,
                "current_price": l.current_price,
                "mrp": l.mrp,
                "mrp_verified": l.mrp_verified,
                "delivery_charge": l.delivery_charge,
                "platform_fee": l.platform_fee,
                "delivery_estimate": f"{l.delivery_days_min}-{l.delivery_days_max} days",
                "in_stock": l.in_stock,
                "return_policy_days": l.return_policy_days,
                "warranty_summary": l.warranty_summary,
                "data_source_mode": l.data_source_mode,
                "last_checked_at": l.last_checked_at.isoformat(),
                "deal_authenticity_score": l_deal["authenticity_score"],
                "seller": {
                    "name": l.seller.name if l.seller else "Platform Seller",
                    "rating": l.seller.rating if l.seller else 4.0,
                    "is_authorized": l.seller.is_authorized if l.seller else False,
                    "fulfillment": l.seller.fulfillment_type if l.seller else "Standard",
                },
                "offers": [
                    {
                        "id": o.id,
                        "title": o.title,
                        "offer_type": o.offer_type,
                        "bank_name": o.bank_name,
                        "discount_type": o.discount_type,
                        "discount_value": o.discount_value,
                        "max_discount": o.max_discount,
                        "min_order_value": o.min_order_value,
                        "stacking_group": o.stacking_group,
                        "is_verified": o.is_verified,
                        "terms_summary": o.terms_summary,
                    }
                    for o in l.offers
                ],
            }
        )

    price_series = []
    if best:
        for h in sorted(best.price_history, key=lambda x: x.recorded_at):
            price_series.append({"date": h.recorded_at.strftime("%Y-%m-%d"), "price": h.price, "source": h.source})

    videos = db.query(ProductVideo).filter(ProductVideo.product_id == p.id).all()

    return {
        "product": {
            "id": p.id,
            "name": p.name,
            "slug": p.slug,
            "model_number": p.model_number,
            "gtin": p.gtin,
            "brand": p.brand.name,
            "category": p.category.name,
            "short_description": p.short_description,
            "image_url": p.image_url,
            "image_source": p.image_source,
            "warranty_months": p.warranty_months,
            "newer_model_announced": p.newer_model_announced,
            "newer_model_name": p.newer_model_name,
            "variants": [{"id": v.id, "name": v.variant_name, "sku": v.sku, "verified_mrp": v.verified_mrp} for v in p.variants],
            "specifications": [{"group": s.spec_group, "key": s.spec_key, "value": s.spec_value} for s in p.specifications],
        },
        "listings": formatted_listings,
        "price_history": price_series,
        "buy_or_wait": buy_wait,
        "forecast": forecast,
        "deal_authenticity": deal,
        "review_intelligence": review_intel,
        "smartbuy_score": smartbuy,
        "total_cost_of_ownership": tco,
        "purchase_regret_risk": regret_risk,
        "alternatives": alternatives,
        "videos": [
            {
                "id": v.id,
                "title": v.title,
                "creator": v.creator,
                "source": v.source,
                "video_type": v.video_type,
                "video_url": v.video_url,
                "duration": v.duration,
                "language": v.language,
            }
            for v in videos
        ],
    }


@router.get("/videos")
def list_all_videos(video_type: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(ProductVideo)
    if video_type:
        q = q.filter(ProductVideo.video_type == video_type)
    rows = q.order_by(ProductVideo.id.desc()).limit(40).all()
    res = []
    for v in rows:
        prod = db.query(Product).filter(Product.id == v.product_id).first()
        res.append(
            {
                "id": v.id,
                "product_id": v.product_id,
                "product_name": prod.name if prod else f"Product #{v.product_id}",
                "title": v.title,
                "creator": v.creator,
                "source": v.source,
                "video_type": v.video_type,
                "video_url": v.video_url,
                "duration": v.duration,
                "language": v.language,
            }
        )
    return {"videos": res}


@router.post("/products/{product_id}/view")
def record_product_view(
    product_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if not user:
        return {"status": "guest"}
    existing = db.query(RecentlyViewed).filter(RecentlyViewed.user_id == user.id, RecentlyViewed.product_id == product_id).first()
    if existing:
        existing.viewed_at = datetime.now(timezone.utc)
    else:
        db.add(RecentlyViewed(user_id=user.id, product_id=product_id))
    db.commit()
    return {"status": "recorded"}


class SavedComparisonCreate(BaseModel):
    title: str
    product_ids: List[int]
    notes: Optional[str] = None


@router.get("/comparisons/saved")
def list_saved_comparisons(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SavedComparison).filter(SavedComparison.user_id == user.id).order_by(SavedComparison.created_at.desc()).all()
    return {"saved": [{"id": r.id, "title": r.title, "product_ids": r.product_ids, "notes": r.notes, "created_at": r.created_at.isoformat()} for r in rows]}


@router.post("/comparisons/saved", status_code=201)
def save_comparison(payload: SavedComparisonCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = SavedComparison(user_id=user.id, title=payload.title.strip(), product_ids=payload.product_ids[:4], notes=payload.notes)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": "saved"}


@router.delete("/comparisons/saved/{comp_id}")
def delete_saved_comparison(comp_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(SavedComparison).filter(SavedComparison.id == comp_id, SavedComparison.user_id == user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Saved comparison not found")
    db.delete(row)
    db.commit()
    return {"status": "deleted"}


@router.get("/comparison")
def compare_products(ids: str = Query(..., description="Comma-separated product IDs"), db: Session = Depends(get_db)):
    try:
        id_list = [int(x.strip()) for x in ids.split(",") if x.strip()][:4]
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid product IDs")

    compared = []
    for pid in id_list:
        try:
            detail = get_product_detail(pid, db=db)
            compared.append(detail)
        except HTTPException:
            continue
    return {"products": compared}


@router.get("/products/{product_id}/smartbuy-score")
def get_product_smartbuy_score(product_id: int, profile: str = "balanced", db: Session = Depends(get_db)):
    return get_product_detail(product_id, profile=profile, db=db)["smartbuy_score"]


@router.get("/products/{product_id}/buy-wait")
def get_product_buy_wait(product_id: int, db: Session = Depends(get_db)):
    return get_product_detail(product_id, db=db)["buy_or_wait"]


@router.get("/products/{product_id}/deal-analysis")
def get_product_deal_analysis(product_id: int, db: Session = Depends(get_db)):
    return get_product_detail(product_id, db=db)["deal_authenticity"]


@router.get("/products/{product_id}/prices")
def get_product_prices(product_id: int, db: Session = Depends(get_db)):
    return {"listings": get_product_detail(product_id, db=db)["listings"]}


@router.get("/products/{product_id}/price-history")
def get_product_price_history_alias(product_id: int, db: Session = Depends(get_db)):
    return {"price_history": get_product_detail(product_id, db=db)["price_history"]}
