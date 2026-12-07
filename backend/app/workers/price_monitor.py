from datetime import datetime, timezone
from typing import Dict
from sqlalchemy.orm import Session

from app.models.models import Notification, PriceAlert, Product, ProductListing, ProductVariant


def run_price_alert_evaluation(db: Session) -> Dict[str, int]:
    """Scheduled worker logic to evaluate active price alerts against current listings."""
    alerts = db.query(PriceAlert).filter(PriceAlert.is_active == True).all()
    evaluated = 0
    triggered = 0

    for alert in alerts:
        evaluated += 1
        listings = (
            db.query(ProductListing)
            .join(ProductVariant)
            .filter(ProductVariant.product_id == alert.product_id)
            .all()
        )
        if not listings:
            continue
        lowest = min(l.current_price for l in listings)
        should_trigger = False
        if alert.condition_type == "below_target" and alert.target_price and lowest <= alert.target_price:
            should_trigger = True
        elif alert.condition_type == "back_in_stock" and any(l.in_stock for l in listings):
            should_trigger = True

        if should_trigger:
            prod = db.query(Product).filter(Product.id == alert.product_id).first()
            alert.triggered_count += 1
            alert.last_triggered_at = datetime.now(timezone.utc)
            db.add(
                Notification(
                    user_id=alert.user_id,
                    title=f"Price Alert: {prod.name if prod else f'Product #{alert.product_id}'}",
                    message=f"Lowest tracked price ₹{lowest:,.0f} matched your '{alert.condition_type}' alert.",
                    channel="in_app",
                    metadata_json={"product_id": alert.product_id, "price": lowest},
                )
            )
            triggered += 1

    db.commit()
    return {"evaluated": evaluated, "triggered": triggered}
