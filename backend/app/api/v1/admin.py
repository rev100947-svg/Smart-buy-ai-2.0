import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.cache import cache
from app.core.database import get_db
from app.integrations.marketplaces.connectors import CONNECTOR_REGISTRY
from app.middleware.auth import require_admin
from app.models.models import (
    AIModeConfig,
    AuditLog,
    BlockedChannel,
    Brand,
    Category,
    DataReport,
    OutboundClick,
    Platform,
    PlatformFeedback,
    PriceAlert,
    PriceHistory,
    Product,
    ProductIdentifier,
    ProductListing,
    ProductMatch,
    ProductVariant,
    Review,
    ScanResult,
    ScanSession,
    SupportContact,
    SystemSetting,
    User,
    ProductVideo,
)
from app.workers.price_monitor import run_price_alert_evaluation

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/overview")
def admin_overview(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    weights_setting = db.query(SystemSetting).filter(SystemSetting.key == "smartbuy_weights").first()
    return {
        "counts": {
            "users": db.query(User).filter(User.is_deleted == False).count(),
            "products": db.query(Product).filter(Product.is_deleted == False).count(),
            "listings": db.query(ProductListing).count(),
            "price_history_points": db.query(PriceHistory).count(),
            "reviews": db.query(Review).count(),
            "active_alerts": db.query(PriceAlert).filter(PriceAlert.is_active == True).count(),
        },
        "cache_backend": cache.backend_name,
        "smartbuy_weights": weights_setting.value_json if weights_setting else {
            "price_competitiveness": 0.30,
            "review_trust": 0.25,
            "delivery_speed": 0.15,
            "seller_reliability": 0.15,
            "warranty_returns": 0.15,
        },
        "connectors": [conn.health_check() for conn in CONNECTOR_REGISTRY.values()],
        "platforms": [
            {
                "code": p.code,
                "name": p.name,
                "connector_type": p.connector_type,
                "health_status": p.health_status,
                "last_sync_at": p.last_sync_at.isoformat() if p.last_sync_at else None,
            }
            for p in db.query(Platform).all()
        ],
    }


class WeightsUpdateRequest(BaseModel):
    weights: Dict[str, float]


@router.put("/scoring-weights")
def update_scoring_weights(payload: WeightsUpdateRequest, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    required = {"price_competitiveness", "review_trust", "delivery_speed", "seller_reliability", "warranty_returns"}
    if not required.issubset(payload.weights.keys()):
        raise HTTPException(status_code=400, detail=f"Missing weight keys. Required: {sorted(required)}")
    setting = db.query(SystemSetting).filter(SystemSetting.key == "smartbuy_weights").first()
    if not setting:
        setting = SystemSetting(key="smartbuy_weights", value_json=payload.weights, updated_by=admin.id)
        db.add(setting)
    else:
        setting.value_json = payload.weights
        setting.updated_by = admin.id
    db.add(AuditLog(actor_user_id=admin.id, action="UPDATE_SMARTBUY_WEIGHTS", resource_type="system_setting", resource_id="smartbuy_weights", details=payload.weights))
    db.commit()
    return {"status": "updated", "weights": setting.value_json}


@router.post("/workers/evaluate-alerts")
def trigger_alert_worker(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    stats = run_price_alert_evaluation(db)
    db.add(AuditLog(actor_user_id=admin.id, action="RUN_ALERT_WORKER", resource_type="worker", details=stats))
    db.commit()
    return {"status": "completed", **stats}


@router.get("/users")
def admin_list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).limit(100).all()
    return {
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "is_active": u.is_active,
                "preferred_language": u.preferred_language,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    }


@router.get("/alerts")
def admin_list_alerts(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    alerts = db.query(PriceAlert).order_by(PriceAlert.created_at.desc()).limit(100).all()
    return {
        "alerts": [
            {
                "id": a.id,
                "user_id": a.user_id,
                "product_id": a.product_id,
                "condition_type": a.condition_type,
                "target_price": a.target_price,
                "is_active": a.is_active,
                "triggered_count": a.triggered_count,
            }
            for a in alerts
        ]
    }


@router.get("/reviews")
def admin_list_reviews(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    revs = db.query(Review).order_by(Review.reviewed_at.desc()).limit(100).all()
    return {
        "reviews": [
            {
                "id": r.id,
                "product_id": r.product_id,
                "author_alias": r.author_alias,
                "rating": r.rating,
                "title": r.title,
                "verified_purchase": r.verified_purchase,
            }
            for r in revs
        ]
    }


@router.delete("/reviews/{review_id}")
def admin_delete_review(review_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Review not found")
    db.delete(rev)
    db.add(AuditLog(actor_user_id=admin.id, action="MODERATE_DELETE_REVIEW", resource_type="review", resource_id=str(review_id)))
    db.commit()
    return {"status": "deleted"}


@router.post("/products/{product_id}/verify-data")
def admin_verify_product_data(product_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    from app.models.models import ProductVariant
    listings = db.query(ProductListing).join(ProductVariant).filter(ProductVariant.product_id == product_id).all()
    if not listings:
        raise HTTPException(status_code=404, detail="No listings found for product")
    for l in listings:
        l.data_source_mode = "manual"
    db.add(AuditLog(actor_user_id=admin.id, action="VERIFY_PRODUCT_DATA", resource_type="product", resource_id=str(product_id)))
    db.commit()
    return {"status": "verified", "listings_updated": len(listings), "data_status": "MANUALLY VERIFIED"}


@router.get("/audit-logs")
def admin_audit_logs(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return {
        "logs": [
            {
                "id": l.id,
                "actor_user_id": l.actor_user_id,
                "action": l.action,
                "resource_type": l.resource_type,
                "resource_id": l.resource_id,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


# --- V2 Admin Governance Endpoints ---
class BulkImportProductItem(BaseModel):
    name: str
    slug: str
    model_number: str
    brand: str
    category_slug: str
    gtin: Optional[str] = None
    price: float
    mrp: Optional[float] = None
    platform_code: str = "amazon_in"
    short_description: str = "Admin imported catalog entry (DEMO DATA)"
    data_source_mode: str = "demo"


class BulkImportRequest(BaseModel):
    format: str = "json"  # json | csv
    items: List[BulkImportProductItem] = []
    csv_text: Optional[str] = None


@router.post("/products/import")
def admin_bulk_import_products(payload: BulkImportRequest, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    records: List[BulkImportProductItem] = list(payload.items)
    if payload.format == "csv" and payload.csv_text:
        reader = csv.DictReader(io.StringIO(payload.csv_text.strip()))
        for row in reader:
            records.append(
                BulkImportProductItem(
                    name=row["name"],
                    slug=row["slug"],
                    model_number=row.get("model_number", row["slug"].upper()),
                    brand=row["brand"],
                    category_slug=row.get("category_slug", "smartphones"),
                    gtin=row.get("gtin") or None,
                    price=float(row["price"]),
                    mrp=float(row["mrp"]) if row.get("mrp") else None,
                    platform_code=row.get("platform_code", "amazon_in"),
                    short_description=row.get("short_description", "Imported product"),
                )
            )

    imported = 0
    queued_matches = 0
    for item in records:
        existing_gtin = db.query(Product).filter((Product.slug == item.slug) | ((Product.gtin == item.gtin) if item.gtin else False)).first()
        if existing_gtin:
            # Queue duplicate review candidate instead of inserting duplicate
            queued_matches += 1
            continue
        brand = db.query(Brand).filter(Brand.name.ilike(item.brand)).first()
        if not brand:
            brand = Brand(name=item.brand.strip(), reliability_score=80.0, service_center_coverage="Pan-India")
            db.add(brand)
            db.flush()
        cat = db.query(Category).filter(Category.slug == item.category_slug.lower()).first()
        if not cat:
            cat = db.query(Category).first()
        plat = db.query(Platform).filter(Platform.code == item.platform_code).first() or db.query(Platform).first()

        prod = Product(
            name=item.name.strip(),
            slug=item.slug.strip().lower(),
            model_number=item.model_number,
            gtin=item.gtin,
            brand_id=brand.id,
            category_id=cat.id,
            short_description=item.short_description,
            image_url="https://images.unsplash.com/photo-1526738549149-8e07eca6c147?w=600&q=80",
            image_source="Admin Bulk Import",
        )
        db.add(prod)
        db.flush()
        var = ProductVariant(product_id=prod.id, variant_name="Standard", sku=f"IMP-{prod.id}-{item.model_number[:10]}", verified_mrp=item.mrp or item.price, is_default=True)
        db.add(var)
        db.flush()
        if item.gtin:
            db.add(ProductIdentifier(product_id=prod.id, variant_id=var.id, gtin=item.gtin, ean=item.gtin, model_number=item.model_number, platform_code=plat.code))
        db.add(
            ProductListing(
                variant_id=var.id,
                platform_id=plat.id,
                external_id=f"IMP{prod.id}",
                product_url=f"{plat.base_url}/dp/IMP{prod.id}",
                current_price=item.price,
                mrp=item.mrp or item.price,
                mrp_verified=True,
                data_source_mode=item.data_source_mode,
            )
        )
        imported += 1

    db.add(AuditLog(actor_user_id=admin.id, action="BULK_IMPORT_PRODUCTS", resource_type="product", details={"imported": imported, "skipped_duplicates": queued_matches}))
    db.commit()
    return {"imported": imported, "skipped_duplicates": queued_matches}


@router.get("/products/export")
def admin_export_products(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    prods = db.query(Product).filter(Product.is_deleted == False).all()
    return {
        "count": len(prods),
        "products": [
            {
                "id": p.id,
                "name": p.name,
                "slug": p.slug,
                "model_number": p.model_number,
                "gtin": p.gtin,
                "brand_id": p.brand_id,
                "category_id": p.category_id,
            }
            for p in prods
        ],
    }


@router.get("/product-matches")
def admin_list_product_matches(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(ProductMatch).order_by(ProductMatch.created_at.desc()).all()
    return {
        "matches": [
            {
                "id": m.id,
                "source_product_id": m.source_product_id,
                "candidate_product_id": m.candidate_product_id,
                "matched_on": m.matched_on,
                "confidence": m.confidence,
                "status": m.status,
            }
            for m in rows
        ]
    }


@router.post("/product-matches/{match_id}/resolve")
def admin_resolve_product_match(match_id: int, status: str = "approved", admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    m = db.query(ProductMatch).filter(ProductMatch.id == match_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Match record not found")
    m.status = status
    m.reviewed_by = admin.id
    db.add(AuditLog(actor_user_id=admin.id, action="RESOLVE_PRODUCT_MATCH", resource_type="product_match", resource_id=str(match_id), details={"status": status}))
    db.commit()
    return {"id": m.id, "status": m.status}


@router.get("/support-contacts")
def admin_list_support_contacts(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(SupportContact).order_by(SupportContact.stale_reports.desc(), SupportContact.entity_name).all()
    return {
        "contacts": [
            {
                "id": c.id,
                "entity_type": c.entity_type,
                "entity_name": c.entity_name,
                "channel_type": c.channel_type,
                "value": c.value,
                "source_url": c.source_url,
                "data_status": c.data_status,
                "stale_reports": c.stale_reports,
                "last_verified_at": c.last_verified_at.isoformat(),
            }
            for c in rows
        ]
    }


@router.post("/support-contacts/{contact_id}/verify")
def admin_verify_support_contact(contact_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    c = db.query(SupportContact).filter(SupportContact.id == contact_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Support contact not found")
    c.data_status = "MANUALLY VERIFIED"
    c.stale_reports = 0
    c.last_verified_at = datetime.now(timezone.utc)
    db.add(AuditLog(actor_user_id=admin.id, action="VERIFY_SUPPORT_CONTACT", resource_type="support_contact", resource_id=str(contact_id)))
    db.commit()
    return {"id": c.id, "data_status": c.data_status}


class AdminVideoCreate(BaseModel):
    product_id: int
    title: str
    creator: str
    video_type: str = "expert_review"
    video_url: str
    youtube_video_id: Optional[str] = None
    language: str = "en"


@router.get("/videos")
def admin_list_videos(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    vids = db.query(ProductVideo).order_by(ProductVideo.id.desc()).limit(50).all()
    blocked = db.query(BlockedChannel).all()
    return {
        "videos": [
            {"id": v.id, "product_id": v.product_id, "title": v.title, "creator": v.creator, "is_pinned": v.is_pinned, "is_hidden": v.is_hidden, "language": v.language}
            for v in vids
        ],
        "blocked_channels": [{"id": b.id, "channel_name": b.channel_name, "reason": b.reason} for b in blocked],
    }


@router.post("/videos", status_code=201)
def admin_add_video(payload: AdminVideoCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    v = ProductVideo(**payload.model_dump(), is_verified_source=True, is_pinned=True)
    db.add(v)
    db.commit()
    return {"id": v.id, "status": "added"}


@router.patch("/videos/{video_id}")
def admin_toggle_video(video_id: int, is_pinned: Optional[bool] = None, is_hidden: Optional[bool] = None, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    v = db.query(ProductVideo).filter(ProductVideo.id == video_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Video not found")
    if is_pinned is not None:
        v.is_pinned = is_pinned
    if is_hidden is not None:
        v.is_hidden = is_hidden
    db.commit()
    return {"id": v.id, "is_pinned": v.is_pinned, "is_hidden": v.is_hidden}


@router.post("/videos/blocklist", status_code=201)
def admin_block_channel(channel_name: str, reason: str = "Quality policy", admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    existing = db.query(BlockedChannel).filter(BlockedChannel.channel_name.ilike(channel_name.strip())).first()
    if not existing:
        db.add(BlockedChannel(channel_name=channel_name.strip(), reason=reason, blocked_by=admin.id))
        db.commit()
    return {"status": "blocked", "channel_name": channel_name}


@router.get("/ai-modes")
def admin_list_ai_modes(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {"modes": [{"slug": m.slug, "name": m.name, "is_active": m.is_active, "system_prompt": m.system_prompt} for m in db.query(AIModeConfig).all()]}


@router.get("/feedback")
def admin_list_feedback(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(PlatformFeedback).order_by(PlatformFeedback.created_at.desc()).limit(50).all()
    return {
        "feedback": [{"id": f.id, "ticket_code": f.ticket_code, "type": f.feedback_type, "subject": f.subject, "status": f.status, "admin_note": f.admin_note} for f in rows],
        "data_reports": [{"id": d.id, "entity_type": d.entity_type, "entity_id": d.entity_id, "reason": d.reason, "status": d.status} for d in db.query(DataReport).order_by(DataReport.created_at.desc()).limit(50).all()],
    }


@router.patch("/feedback/{ticket_code}")
def admin_update_feedback(ticket_code: str, status: str = "in_review", admin_note: Optional[str] = None, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    fb = db.query(PlatformFeedback).filter(PlatformFeedback.ticket_code == ticket_code.upper()).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Ticket not found")
    fb.status = status
    if admin_note is not None:
        fb.admin_note = admin_note
    db.commit()
    return {"ticket_code": fb.ticket_code, "status": fb.status}


@router.get("/scan-quality")
def admin_scan_quality(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    total_scans = db.query(ScanSession).count()
    confirmed = db.query(ScanResult).filter(ScanResult.confirmed_by_user == True).count()
    total_clicks = db.query(OutboundClick).count()
    return {
        "total_scans": total_scans,
        "confirmed_scan_matches": confirmed,
        "outbound_affiliate_clicks": total_clicks,
        "privacy_compliance": "Images not stored unless opt-in explicitly granted.",
    }
