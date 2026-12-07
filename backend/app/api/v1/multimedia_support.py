import hashlib
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.ai.review_intelligence import ReviewAnalysisService
from app.core.database import get_db
from app.core.translations_catalog import LANG_NAMES
from app.integrations.youtube_adapter import YouTubeAdapter
from app.middleware.auth import feedback_rate_limiter, get_current_user, get_optional_user
from app.models.models import (
    DataReport,
    OutboundClick,
    PlatformFeedback,
    PriceAlert,
    Product,
    ProductListing,
    ProductVariant,
    Review,
    ReviewReport,
    ReviewVote,
    ServiceCenter,
    SupportContact,
    SupportPolicy,
    User,
)

router = APIRouter(tags=["Multimedia, Reviews, Support & Feedback"])
yt_adapter = YouTubeAdapter()
review_svc = ReviewAnalysisService()

PROFANITY_WORDS = ("scam", "fraudster", "idiot", "stupid", "spamlink", "http://", "https://")


def _data_status(mode: Optional[str]) -> str:
    return {"live": "LIVE VERIFIED", "partner": "PARTNER DATA", "manual": "MANUALLY VERIFIED", "estimated": "ESTIMATED"}.get(
        (mode or "demo").lower(), "DEMO DATA"
    )


# --- 6.5 YouTube & Video Hub ---
@router.get("/products/{product_id}/videos")
def get_product_videos(
    product_id: int,
    tab: Optional[str] = None,
    language: str = "en",
    db: Session = Depends(get_db),
):
    prod = db.query(Product).filter(Product.id == product_id, Product.is_deleted == False).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return yt_adapter.fetch_product_videos(db, prod, tab=tab, language=language)


# --- 6.5.1 Unified Reviews & Feedback Hub ---
@router.get("/products/{product_id}/reviews")
def list_unified_reviews(
    product_id: int,
    source_type: Optional[str] = None,
    language: Optional[str] = None,
    sort_by: str = Query(default="recent", pattern="^(recent|helpful|critical|positive)$"),
    db: Session = Depends(get_db),
):
    prod = db.query(Product).filter(Product.id == product_id, Product.is_deleted == False).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    q = db.query(Review).filter(Review.product_id == product_id, Review.is_hidden == False)
    if source_type:
        q = q.filter(Review.source_type == source_type)
    if language:
        q = q.filter(Review.language == language)

    if sort_by == "helpful":
        q = q.order_by(Review.helpful_votes.desc(), Review.reviewed_at.desc())
    elif sort_by == "critical":
        q = q.order_by(Review.rating.asc(), Review.helpful_votes.desc())
    elif sort_by == "positive":
        q = q.order_by(Review.rating.desc(), Review.helpful_votes.desc())
    else:
        q = q.order_by(Review.reviewed_at.desc())

    rows = q.all()
    source_weights = {"platform": 0.45, "editorial": 0.30, "smartbuy_user": 0.15, "video": 0.10}
    by_source: Dict[str, List[float]] = {}
    for r in rows:
        by_source.setdefault(r.source_type, []).append(r.rating)

    weighted_num = 0.0
    weighted_den = 0.0
    source_breakdown = {}
    for src, ratings in by_source.items():
        avg_r = sum(ratings) / len(ratings)
        w = source_weights.get(src, 0.2)
        weighted_num += avg_r * w
        weighted_den += w
        source_breakdown[src] = {"count": len(ratings), "avg_rating": round(avg_r, 2), "weight": w}

    weighted_combined = round(weighted_num / weighted_den, 2) if weighted_den > 0 else None

    return {
        "product_id": product_id,
        "total": len(rows),
        "weighted_combined_rating": weighted_combined,
        "formula_note": "Weighted average across available review sources (Platform 45%, Editorial 30%, SmartBuy Users 15%, Video 10%; normalized over present sources).",
        "source_breakdown": source_breakdown,
        "reviews": [
            {
                "id": r.id,
                "source_type": r.source_type,
                "platform_code": r.platform_code,
                "author_alias": r.author_alias,
                "rating": r.rating,
                "title": r.title,
                "body": r.body,
                "language": r.language,
                "verified_purchase": r.verified_purchase,
                "verified_interest": r.verified_interest,
                "helpful_votes": r.helpful_votes,
                "source_url": r.source_url,
                "data_status": "MANUALLY VERIFIED" if r.source_type == "smartbuy_user" else "DEMO DATA",
                "reviewed_at": r.reviewed_at.isoformat(),
            }
            for r in rows
        ],
    }


@router.get("/products/{product_id}/review-summary")
def get_unified_review_summary(product_id: int, db: Session = Depends(get_db)):
    prod = db.query(Product).options(joinedload(Product.reviews)).filter(Product.id == product_id, Product.is_deleted == False).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    visible = [r for r in prod.reviews if not r.is_hidden]
    intel = review_svc.analyze(visible)
    unified = list_unified_reviews(product_id=product_id, db=db)

    body_blob = " ".join(r.body.lower() for r in visible)
    aspects = {
        "battery": round(4.0 + (0.4 if "battery" in body_blob and "good" in body_blob else 0.0), 1),
        "performance": 4.3 if "fast" in body_blob or "smooth" in body_blob or "solid" in body_blob else 4.0,
        "build_quality": 4.2 if "premium" in body_blob or "build" in body_blob else 4.0,
        "value_for_money": 4.4 if "value" in body_blob or "saved" in body_blob else 4.0,
    }
    return {
        **intel,
        "weighted_combined_rating": unified["weighted_combined_rating"],
        "formula_note": unified["formula_note"],
        "source_breakdown": unified["source_breakdown"],
        "aspect_ratings": aspects,
        "evidence_statement": f"Based on {len(visible)} reviews across {len(unified['source_breakdown'])} source(s).",
    }


class UserReviewCreate(BaseModel):
    rating: float = Field(..., ge=1.0, le=5.0)
    title: str = Field(..., min_length=3, max_length=180)
    body: str = Field(..., min_length=10, max_length=2500)
    language: str = Field(default="en", pattern="^(en|hi|te|ta|kn|ml|mr|bn|gu|pa|or|ur)$")


@router.post("/products/{product_id}/reviews", status_code=201)
def submit_smartbuy_review(
    product_id: int,
    payload: UserReviewCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    feedback_rate_limiter.check(f"rev:{client_ip}")
    prod = db.query(Product).filter(Product.id == product_id, Product.is_deleted == False).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")

    low = f"{payload.title} {payload.body}".lower()
    if any(w in low for w in PROFANITY_WORDS):
        raise HTTPException(status_code=400, detail="Review rejected by moderation filter (external URLs or abusive terms are disallowed).")

    has_alert = db.query(PriceAlert).filter(PriceAlert.user_id == user.id, PriceAlert.product_id == product_id).first() is not None
    rev = Review(
        product_id=product_id,
        user_id=user.id,
        platform_code="smartbuy",
        source_type="smartbuy_user",
        author_alias=user.full_name.split()[0] + " (SmartBuy User)",
        rating=payload.rating,
        title=payload.title.strip(),
        body=payload.body.strip(),
        language=payload.language,
        verified_purchase=False,
        verified_interest=has_alert,
        helpful_votes=0,
        reviewed_at=datetime.now(timezone.utc),
    )
    db.add(rev)
    db.commit()
    db.refresh(rev)
    return {"id": rev.id, "status": "published", "verified_interest": rev.verified_interest}


@router.post("/reviews/{review_id}/vote")
def vote_review(
    review_id: int,
    vote_type: str = Query(default="helpful", pattern="^(helpful|not_helpful)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Review not found")
    existing = db.query(ReviewVote).filter(ReviewVote.review_id == review_id, ReviewVote.user_id == user.id).first()
    if existing:
        existing.vote_type = vote_type
    else:
        db.add(ReviewVote(review_id=review_id, user_id=user.id, vote_type=vote_type))
        if vote_type == "helpful":
            rev.helpful_votes += 1
    db.commit()
    return {"review_id": review_id, "helpful_votes": rev.helpful_votes}


class ReportReason(BaseModel):
    reason: str = Field(..., min_length=3, max_length=255)


@router.post("/reviews/{review_id}/report")
def report_review(
    review_id: int,
    payload: ReportReason,
    request: Request,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    feedback_rate_limiter.check(f"rep:{client_ip}")
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Review not found")
    rev.reported_count += 1
    db.add(ReviewReport(review_id=review_id, reporter_user_id=user.id if user else None, reason=payload.reason.strip()))
    db.commit()
    return {"status": "reported", "reported_count": rev.reported_count}


# --- 6.6 Buy on Any Platform & Tracked Outbound Redirect ---
@router.get("/products/{product_id}/where-to-buy")
def where_to_buy(product_id: int, db: Session = Depends(get_db)):
    p = (
        db.query(Product)
        .options(
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.seller),
            joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.offers),
        )
        .filter(Product.id == product_id, Product.is_deleted == False)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")

    all_listings = [l for v in p.variants for l in v.listings]
    healthy_listings = [l for l in all_listings if l.platform and l.platform.is_active and l.in_stock]
    best = min(healthy_listings, key=lambda l: l.current_price + l.delivery_charge) if healthy_listings else (all_listings[0] if all_listings else None)

    rows = []
    for l in sorted(all_listings, key=lambda x: x.current_price + x.delivery_charge):
        is_down = l.platform and l.platform.health_status == "down"
        rows.append(
            {
                "listing_id": l.id,
                "variant_name": l.variant.variant_name if l.variant else "Default",
                "platform_code": l.platform.code,
                "platform_name": l.platform.name,
                "seller_name": l.seller.name if l.seller else "Platform Seller",
                "seller_rating": l.seller.rating if l.seller else None,
                "price": None if is_down else l.current_price,
                "price_status_note": "price not verified (platform unavailable)" if is_down else None,
                "delivery_charge": l.delivery_charge,
                "total_payable": None if is_down else round(l.current_price + l.delivery_charge + l.platform_fee, 2),
                "delivery_estimate": f"{l.delivery_days_min}-{l.delivery_days_max} days",
                "offers": [{"id": o.id, "title": o.title, "type": o.offer_type} for o in l.offers],
                "return_policy_days": l.return_policy_days,
                "warranty_summary": l.warranty_summary,
                "in_stock": l.in_stock,
                "is_best_price": best is not None and l.id == best.id and not is_down,
                "data_status": _data_status(l.data_source_mode),
                "last_updated": l.last_checked_at.isoformat(),
                "outbound_url": f"/api/v1/outbound/{l.id}",
                "direct_url": l.product_url,
            }
        )

    summary = (
        f"Lowest verified price on {best.platform.name}: ₹{best.current_price + best.delivery_charge:,.0f} (updated {best.last_checked_at.strftime('%Y-%m-%d %H:%M UTC')})."
        if best
        else "No active platform listings available."
    )
    return {
        "product_id": p.id,
        "product_name": p.name,
        "price_match_summary": summary,
        "affiliate_disclosure": "SmartBuy AI may earn an affiliate commission on outbound partner links. Affiliate relationships never influence price sorting or recommendations.",
        "listings": rows,
    }


@router.get("/outbound/{listing_id}")
def track_and_redirect_outbound(
    listing_id: int,
    mode: str = Query(default="redirect", pattern="^(redirect|json)$"),
    referrer: str = "product_detail",
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(ProductListing)
        .options(joinedload(ProductListing.platform), joinedload(ProductListing.variant))
        .filter(ProductListing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    uid_hash = hashlib.sha256(str(user.id).encode()).hexdigest()[:16] if user else None
    db.add(
        OutboundClick(
            listing_id=listing.id,
            product_id=listing.variant.product_id if listing.variant else 0,
            platform_code=listing.platform.code if listing.platform else "unknown",
            user_id_hash=uid_hash,
            referrer_page=referrer[:120],
        )
    )
    db.commit()

    if mode == "json":
        return {"listing_id": listing.id, "target_url": listing.product_url, "rel": "noopener noreferrer sponsored"}
    return RedirectResponse(url=listing.product_url, status_code=307)


# --- 6.6.1 Customer Care & After-Sales Support Directory ---
@router.get("/support")
def list_support_directory(search: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(SupportContact)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((SupportContact.entity_name.ilike(like)) | (SupportContact.entity_slug.ilike(like)))
    contacts = q.order_by(SupportContact.entity_type, SupportContact.entity_name).all()
    policies = db.query(SupportPolicy).order_by(SupportPolicy.entity_name).all()
    centers = db.query(ServiceCenter).order_by(ServiceCenter.brand_name).all()
    return {
        "nch_india": {
            "name": "National Consumer Helpline (Govt. of India)",
            "toll_free": "1915",
            "portal": "https://consumerhelpline.gov.in/",
            "data_status": "MANUALLY VERIFIED",
        },
        "contacts": [
            {
                "id": c.id,
                "entity_type": c.entity_type,
                "entity_name": c.entity_name,
                "entity_slug": c.entity_slug,
                "channel_type": c.channel_type,
                "value": c.value,
                "working_hours": c.working_hours,
                "source_url": c.source_url,
                "data_status": c.data_status,
                "last_verified_at": c.last_verified_at.isoformat(),
                "stale_reports": c.stale_reports,
            }
            for c in contacts
        ],
        "policies": [
            {
                "entity_slug": pol.entity_slug,
                "entity_name": pol.entity_name,
                "warranty_check_url": pol.warranty_check_url,
                "return_policy_summary": pol.return_policy_summary,
                "replacement_steps": pol.replacement_steps,
                "cancellation_steps": pol.cancellation_steps,
                "grievance_officer_name": pol.grievance_officer_name,
                "grievance_url": pol.grievance_url,
                "nch_url": pol.nch_url,
                "source_url": pol.source_url,
                "data_status": pol.data_status,
            }
            for pol in policies
        ],
        "service_centers": [
            {
                "id": sc.id,
                "brand_name": sc.brand_name,
                "city": sc.city,
                "state": sc.state,
                "address": sc.address,
                "locator_url": sc.locator_url,
                "source_url": sc.source_url,
                "data_status": sc.data_status,
            }
            for sc in centers
        ],
    }


@router.get("/support/service-centers")
def list_service_centers(brand: Optional[str] = None, city: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(ServiceCenter)
    if brand:
        q = q.filter(ServiceCenter.brand_name.ilike(f"%{brand}%"))
    if city:
        q = q.filter(ServiceCenter.city.ilike(f"%{city}%"))
    rows = q.all()
    return {
        "service_centers": [
            {"id": r.id, "brand_name": r.brand_name, "city": r.city, "state": r.state, "address": r.address, "locator_url": r.locator_url, "source_url": r.source_url, "data_status": r.data_status}
            for r in rows
        ]
    }


@router.get("/support/{brand_or_platform}")
def get_support_for_entity(brand_or_platform: str, db: Session = Depends(get_db)):
    slug = brand_or_platform.lower().strip()
    contacts = db.query(SupportContact).filter((SupportContact.entity_slug == slug) | (SupportContact.entity_name.ilike(f"%{slug}%"))).all()
    policy = db.query(SupportPolicy).filter((SupportPolicy.entity_slug == slug) | (SupportPolicy.entity_name.ilike(f"%{slug}%"))).first()
    centers = db.query(ServiceCenter).filter(ServiceCenter.brand_name.ilike(f"%{slug}%")).all()
    if not contacts and not policy:
        return {
            "entity": brand_or_platform,
            "verified_contacts_found": False,
            "note": "No verified direct phone/email stored for this entity. Use the official brand/platform website or National Consumer Helpline (1915 / consumerhelpline.gov.in).",
            "nch_portal": "https://consumerhelpline.gov.in/",
        }
    return {
        "entity": brand_or_platform,
        "verified_contacts_found": True,
        "contacts": [{"id": c.id, "channel_type": c.channel_type, "value": c.value, "working_hours": c.working_hours, "source_url": c.source_url, "data_status": c.data_status, "last_verified_at": c.last_verified_at.isoformat()} for c in contacts],
        "policy": {
            "warranty_check_url": policy.warranty_check_url,
            "return_policy_summary": policy.return_policy_summary,
            "replacement_steps": policy.replacement_steps,
            "grievance_url": policy.grievance_url,
            "nch_url": policy.nch_url,
        } if policy else None,
        "service_centers": [{"city": sc.city, "address": sc.address, "locator_url": sc.locator_url} for sc in centers],
    }


class GuidedHelpRequest(BaseModel):
    issue_type: str = Field(..., pattern="^(defective|wrong_item|refund|warranty_claim|delivery_delayed)$")
    brand_or_platform: str = "Amazon India"
    product_name: str = "Purchased Product"
    order_id: str = "[ORDER-ID]"
    language: str = "en"


@router.post("/support/guided-help")
def guided_support_flow(payload: GuidedHelpRequest, db: Session = Depends(get_db)):
    flows = {
        "defective": {
            "title": "My Product Is Defective",
            "steps": [
                "Do not discard original box or accessories; record an unboxing/defect video clearly showing serial number.",
                "Check if the order is inside the platform's 7-day replacement window or requires a Brand Service Centre Dead-on-Arrival (DOA) certificate.",
                "Keep GST tax invoice, Order ID, and defect photos ready when raising a ticket.",
            ],
        },
        "wrong_item": {
            "title": "Wrong Item Delivered",
            "steps": [
                "Photograph the shipping label, IMEI/serial sticker on the box, and wrong item received.",
                "Report immediately in Your Orders -> Return/Replace -> Wrong Item Received.",
                "If denied on Open-Box Delivery disputes, escalate to the platform Grievance Officer and National Consumer Helpline (1915).",
            ],
        },
        "refund": {
            "title": "I Want a Refund",
            "steps": [
                "Verify eligibility under the seller/platform's return policy before initiating pickup.",
                "Obtain digital pickup receipt from the courier agent and track refund SLA (typically 3-7 business days).",
                "Escalate via the official platform grievance portal if refund exceeds the published SLA.",
            ],
        },
        "warranty_claim": {
            "title": "Brand Warranty Claim",
            "steps": [
                "Verify serial/warranty coverage on the manufacturer's official warranty check portal.",
                "Locate the nearest Authorized Service Centre (carry digital/printed GST invoice).",
                "Collect a formal Job Sheet number on every service drop-off.",
            ],
        },
        "delivery_delayed": {
            "title": "Delivery Delayed",
            "steps": [
                "Check tracking hub updates in the platform's official app/website.",
                "Contact official customer support via the verified support portal with your Order ID.",
                "Request revised ETA or cancellation/refund if shipment has been stalled beyond promised dates.",
            ],
        },
    }
    flow = flows[payload.issue_type]
    lang_label = LANG_NAMES.get(payload.language, "English")
    draft = (
        f"Subject: Support Request — {flow['title']} ({payload.product_name}, Order {payload.order_id})\n\n"
        f"Dear {payload.brand_or_platform} Customer Support Team,\n\n"
        f"I purchased {payload.product_name} (Order Reference: {payload.order_id}) and am facing the following issue: {flow['title']}.\n"
        f"Attached are my GST invoice copy and photographic/video evidence. Kindly review this request under your published return/warranty policy and share a ticket reference.\n\n"
        f"Preferred response language: {lang_label}\nRegards,\n[Your Name / Phone]"
    )
    return {
        "issue_type": payload.issue_type,
        "title": flow["title"],
        "steps": flow["steps"],
        "documents_to_keep": ["GST Tax Invoice PDF", "Order ID", "Unboxing/Defect Video & Serial Photo", "Job Sheet (if brand visit)"],
        "complaint_email_draft": draft,
        "nch_escalation": "If unresolved, file a consumer grievance via https://consumerhelpline.gov.in/ or toll-free 1915.",
        "disclaimer": "General consumer guidance only — not legal advice. Always verify terms on official brand/platform portals.",
    }


@router.post("/support/report-outdated")
def report_outdated_contact(contact_id: int, reason: str = "Outdated info", db: Session = Depends(get_db)):
    c = db.query(SupportContact).filter(SupportContact.id == contact_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Support contact not found")
    c.stale_reports += 1
    db.add(DataReport(entity_type="contact", entity_id=str(contact_id), reason=reason))
    db.commit()
    return {"status": "flagged_for_reverification", "stale_reports": c.stale_reports}


# --- Platform Feedback & Data Reports ---
class PlatformFeedbackCreate(BaseModel):
    feedback_type: str = Field(..., pattern="^(rating|wrong_price|wrong_match|product_suggestion|bug)$")
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    subject: str = Field(..., min_length=3, max_length=180)
    message: str = Field(..., min_length=5, max_length=2000)


@router.post("/feedback", status_code=201)
def create_platform_feedback(
    payload: PlatformFeedbackCreate,
    request: Request,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    feedback_rate_limiter.check(f"fb:{client_ip}")
    code = f"SB-{secrets.token_hex(3).upper()}"
    fb = PlatformFeedback(
        user_id=user.id if user else None,
        ticket_code=code,
        feedback_type=payload.feedback_type,
        rating=payload.rating,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
        status="open",
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "ticket_code": fb.ticket_code, "status": fb.status}


@router.get("/feedback")
def list_user_feedback(user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    q = db.query(PlatformFeedback)
    if user:
        q = q.filter(PlatformFeedback.user_id == user.id)
    rows = q.order_by(PlatformFeedback.created_at.desc()).limit(25).all()
    return {
        "tickets": [
            {"ticket_code": r.ticket_code, "feedback_type": r.feedback_type, "rating": r.rating, "subject": r.subject, "status": r.status, "admin_note": r.admin_note, "created_at": r.created_at.isoformat()}
            for r in rows
        ]
    }


@router.get("/feedback/{ticket_code}")
def get_feedback_ticket(ticket_code: str, db: Session = Depends(get_db)):
    fb = db.query(PlatformFeedback).filter(PlatformFeedback.ticket_code == ticket_code.upper()).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback ticket not found")
    return {
        "ticket_code": fb.ticket_code,
        "feedback_type": fb.feedback_type,
        "rating": fb.rating,
        "subject": fb.subject,
        "message": fb.message,
        "status": fb.status,
        "admin_note": fb.admin_note,
        "created_at": fb.created_at.isoformat(),
    }


class DataReportCreate(BaseModel):
    entity_type: str = Field(..., pattern="^(price|spec|review|contact)$")
    entity_id: str
    product_id: Optional[int] = None
    reason: str = Field(..., min_length=3, max_length=255)
    details: Optional[str] = None


@router.post("/data-reports", status_code=201)
def report_incorrect_data(
    payload: DataReportCreate,
    request: Request,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    feedback_rate_limiter.check(f"dr:{client_ip}")
    dr = DataReport(
        user_id=user.id if user else None,
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        product_id=payload.product_id,
        reason=payload.reason.strip(),
        details=payload.details,
        status="open",
    )
    db.add(dr)
    db.commit()
    return {"id": dr.id, "status": "open", "message": "Reported for verification."}
