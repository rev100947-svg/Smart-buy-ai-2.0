from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import (
    Notification,
    PriceAlert,
    Product,
    ProductListing,
    ProductVariant,
    PurchaseRecord,
    RecentlyViewed,
    SavedComparison,
    User,
    Wishlist,
    WishlistItem,
)
from app.schemas.schemas import PriceAlertCreate, PriceAlertUpdate, PurchaseCreate, WishlistAddRequest

router = APIRouter(tags=["User Actions & Dashboard"])


@router.get("/dashboard")
def get_user_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wishlist = db.query(Wishlist).options(joinedload(Wishlist.items)).filter(Wishlist.user_id == user.id).first()
    alerts_count = db.query(PriceAlert).filter(PriceAlert.user_id == user.id, PriceAlert.is_active == True).count()
    unread_notifs = db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read == False).count()
    purchases = db.query(PurchaseRecord).filter(PurchaseRecord.user_id == user.id).all()
    saved_comps = db.query(SavedComparison).filter(SavedComparison.user_id == user.id).count()
    recent_count = db.query(RecentlyViewed).filter(RecentlyViewed.user_id == user.id).count()

    return {
        "user": {"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role},
        "stats": {
            "watchlist_count": len(wishlist.items) if wishlist else 0,
            "active_alerts": alerts_count,
            "unread_notifications": unread_notifs,
            "tracked_purchases": len(purchases),
            "saved_comparisons": saved_comps,
            "recently_viewed_count": recent_count,
        },
    }


@router.get("/users/recently-viewed")
def get_recently_viewed(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(RecentlyViewed).filter(RecentlyViewed.user_id == user.id).order_by(RecentlyViewed.viewed_at.desc()).limit(10).all()
    res = []
    for rv in rows:
        prod = db.query(Product).options(joinedload(Product.brand), joinedload(Product.variants).joinedload(ProductVariant.listings)).filter(Product.id == rv.product_id).first()
        if not prod:
            continue
        listings = [l for v in prod.variants for l in v.listings]
        best_p = min((l.current_price for l in listings), default=None)
        res.append({"id": prod.id, "name": prod.name, "brand": prod.brand.name, "image_url": prod.image_url, "lowest_price": best_p, "viewed_at": rv.viewed_at.isoformat()})
    return {"items": res}


@router.get("/wishlist")
def get_wishlist(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = db.query(Wishlist).options(joinedload(Wishlist.items)).filter(Wishlist.user_id == user.id).first()
    if not wl:
        return {"items": []}
    result = []
    for item in wl.items:
        prod = db.query(Product).options(joinedload(Product.variants).joinedload(ProductVariant.listings)).filter(Product.id == item.product_id).first()
        if not prod:
            continue
        listings = [l for v in prod.variants for l in v.listings]
        best_price = min((l.current_price for l in listings), default=None)
        result.append(
            {
                "id": item.id,
                "product_id": prod.id,
                "product_name": prod.name,
                "image_url": prod.image_url,
                "current_lowest_price": best_price,
                "target_price": item.target_price,
                "notes": item.notes,
            }
        )
    return {"items": result}


@router.post("/wishlist")
def add_to_wishlist(payload: WishlistAddRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = db.query(Wishlist).filter(Wishlist.user_id == user.id).first()
    if not wl:
        wl = Wishlist(user_id=user.id, name="My SmartBuy Watchlist")
        db.add(wl)
        db.flush()
    existing = db.query(WishlistItem).filter(WishlistItem.wishlist_id == wl.id, WishlistItem.product_id == payload.product_id).first()
    if existing:
        existing.target_price = payload.target_price
        existing.notes = payload.notes
    else:
        db.add(WishlistItem(wishlist_id=wl.id, product_id=payload.product_id, variant_id=payload.variant_id, target_price=payload.target_price, notes=payload.notes))
    db.commit()
    return {"status": "saved"}


@router.delete("/wishlist/{item_id}")
def remove_from_wishlist(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = db.query(Wishlist).filter(Wishlist.user_id == user.id).first()
    if not wl:
        raise HTTPException(status_code=404, detail="Wishlist not found")
    item = db.query(WishlistItem).filter(WishlistItem.id == item_id, WishlistItem.wishlist_id == wl.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wishlist item not found")
    db.delete(item)
    db.commit()
    return {"status": "deleted"}


@router.get("/alerts")
def list_alerts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    alerts = db.query(PriceAlert).filter(PriceAlert.user_id == user.id).order_by(PriceAlert.created_at.desc()).all()
    res = []
    for a in alerts:
        prod = db.query(Product).filter(Product.id == a.product_id).first()
        res.append(
            {
                "id": a.id,
                "product_id": a.product_id,
                "product_name": prod.name if prod else f"Product #{a.product_id}",
                "condition_type": a.condition_type,
                "target_price": a.target_price,
                "channels": a.channels,
                "is_active": a.is_active,
                "triggered_count": a.triggered_count,
                "last_triggered_at": a.last_triggered_at.isoformat() if a.last_triggered_at else None,
            }
        )
    return {"alerts": res}


@router.post("/alerts", status_code=201)
def create_alert(payload: PriceAlertCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == payload.product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")

    listings = db.query(ProductListing).join(ProductVariant).filter(ProductVariant.product_id == prod.id).all()
    lowest = min((l.current_price for l in listings), default=None)

    eff_target = payload.target_price
    if payload.condition_type == "percentage_drop" and payload.drop_percentage and lowest:
        eff_target = round(lowest * (1.0 - payload.drop_percentage / 100.0), 2)

    alert = PriceAlert(
        user_id=user.id,
        product_id=payload.product_id,
        condition_type=payload.condition_type,
        target_price=eff_target,
        channels=payload.channels,
        is_active=True,
    )
    db.add(alert)
    db.flush()

    if lowest is not None and payload.condition_type == "below_target" and eff_target and lowest <= eff_target:
        alert.triggered_count += 1
        alert.last_triggered_at = datetime.now(timezone.utc)
        db.add(
            Notification(
                user_id=user.id,
                title=f"Price Alert Triggered: {prod.name}",
                message=f"Current lowest price ₹{lowest:,.0f} meets your target of ₹{eff_target:,.0f}.",
                channel="in_app",
                metadata_json={"product_id": prod.id, "price": lowest},
            )
        )

    db.commit()
    db.refresh(alert)
    return {"id": alert.id, "status": "created", "target_price": eff_target, "triggered_immediately": alert.triggered_count > 0}


@router.patch("/alerts/{alert_id}")
def update_alert(alert_id: int, payload: PriceAlertUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    alert = db.query(PriceAlert).filter(PriceAlert.id == alert_id, PriceAlert.user_id == user.id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    if payload.is_active is not None:
        alert.is_active = payload.is_active
    if payload.target_price is not None:
        alert.target_price = payload.target_price
    if payload.channels is not None:
        alert.channels = payload.channels
    db.commit()
    return {"status": "updated", "is_active": alert.is_active}


@router.delete("/alerts/{alert_id}")
def delete_alert(alert_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    alert = db.query(PriceAlert).filter(PriceAlert.id == alert_id, PriceAlert.user_id == user.id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()
    return {"status": "deleted"}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notifs = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(50).all()
    return {
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "channel": n.channel,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in notifs
        ]
    }


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"status": "read"}


@router.get("/purchases")
def list_purchases(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    records = db.query(PurchaseRecord).filter(PurchaseRecord.user_id == user.id).order_by(PurchaseRecord.purchase_date.desc()).all()
    res = []
    for r in records:
        prod = db.query(Product).options(joinedload(Product.variants).joinedload(ProductVariant.listings)).filter(Product.id == r.product_id).first()
        listings = [l for v in prod.variants for l in v.listings] if prod else []
        current_lowest = min((l.current_price for l in listings), default=r.purchase_price)
        diff = r.purchase_price - current_lowest
        res.append(
            {
                "id": r.id,
                "product_id": r.product_id,
                "product_name": prod.name if prod else f"Product #{r.product_id}",
                "platform_code": r.platform_code,
                "purchase_price": r.purchase_price,
                "current_lowest_price": current_lowest,
                "price_drop_since_purchase": round(max(0.0, diff), 2),
                "purchase_date": r.purchase_date.isoformat(),
                "policy_guidance": (
                    "Price dropped significantly. Check platform return/replacement window; note that Indian marketplaces generally do not offer automatic post-purchase price-match refunds."
                    if diff > 500
                    else "Current price is at or above your purchase price."
                ),
            }
        )
    return {"purchases": res}


@router.post("/purchases", status_code=201)
def create_purchase(payload: PurchaseCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prod = db.query(Product).filter(Product.id == payload.product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    rec = PurchaseRecord(
        user_id=user.id,
        product_id=payload.product_id,
        platform_code=payload.platform_code,
        purchase_price=payload.purchase_price,
        purchase_date=payload.purchase_date or datetime.now(timezone.utc),
        order_ref_masked=payload.order_ref_masked,
        notes=payload.notes,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": "recorded"}
