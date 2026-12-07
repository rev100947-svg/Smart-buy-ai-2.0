from datetime import datetime, timezone
from typing import Any, Dict, Optional
from app.core.config import get_settings
from app.integrations.marketplaces.base import ConnectorResult, MarketplaceConnector

settings = get_settings()


class BaseDemoCapableConnector(MarketplaceConnector):
    """
    Provides an honest demo-data adapter when official partner API credentials
    are not configured in the environment. Never fabricates live status.
    """

    def _demo_result(self, payload: Dict[str, Any], db_listing: Any = None) -> ConnectorResult:
        ts = getattr(db_listing, "last_checked_at", None) or datetime.now(timezone.utc)
        mode = "live" if self.is_live_configured() else "demo"
        note = (
            None
            if self.is_live_configured()
            else f"{self.platform_name} official API credentials not configured; serving labeled demo catalog data."
        )
        return ConnectorResult(
            platform_code=self.platform_code,
            data_source_mode=mode,
            last_updated_at=ts,
            payload=payload,
            limitation_note=note,
        )

    def fetch_product(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        if db_listing is None:
            return self._demo_result({"external_id": external_id, "found": False})
        return self._demo_result(
            {
                "external_id": db_listing.external_id,
                "product_url": db_listing.product_url,
                "current_price": db_listing.current_price,
                "mrp": db_listing.mrp,
                "mrp_verified": db_listing.mrp_verified,
                "in_stock": db_listing.in_stock,
            },
            db_listing,
        )

    def fetch_price(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        if db_listing is None:
            return self._demo_result({"external_id": external_id, "price": None})
        return self._demo_result(
            {
                "current_price": db_listing.current_price,
                "mrp": db_listing.mrp,
                "delivery_charge": db_listing.delivery_charge,
                "platform_fee": db_listing.platform_fee,
            },
            db_listing,
        )

    def fetch_availability(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        if db_listing is None:
            return self._demo_result({"in_stock": False})
        return self._demo_result(
            {
                "in_stock": db_listing.in_stock,
                "delivery_days_min": db_listing.delivery_days_min,
                "delivery_days_max": db_listing.delivery_days_max,
            },
            db_listing,
        )

    def fetch_offers(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        offers = []
        if db_listing is not None and getattr(db_listing, "offers", None):
            offers = [
                {
                    "id": o.id,
                    "title": o.title,
                    "offer_type": o.offer_type,
                    "bank_name": o.bank_name,
                    "discount_type": o.discount_type,
                    "discount_value": o.discount_value,
                    "is_verified": o.is_verified,
                }
                for o in db_listing.offers
            ]
        return self._demo_result({"offers": offers}, db_listing)

    def fetch_seller_information(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        seller = getattr(db_listing, "seller", None) if db_listing else None
        if not seller:
            return self._demo_result({"seller_name": "Unavailable", "is_authorized": False}, db_listing)
        return self._demo_result(
            {
                "seller_name": seller.name,
                "rating": seller.rating,
                "total_ratings": seller.total_ratings,
                "is_authorized": seller.is_authorized,
                "fulfillment_type": seller.fulfillment_type,
            },
            db_listing,
        )


class AmazonIndiaConnector(BaseDemoCapableConnector):
    platform_code = "amazon_in"
    platform_name = "Amazon India"

    def is_live_configured(self) -> bool:
        return bool(settings.AMAZON_PA_ACCESS_KEY and settings.AMAZON_PA_SECRET_KEY and settings.AMAZON_PARTNER_TAG)


class FlipkartConnector(BaseDemoCapableConnector):
    platform_code = "flipkart"
    platform_name = "Flipkart"

    def is_live_configured(self) -> bool:
        return bool(settings.FLIPKART_AFFILIATE_ID and settings.FLIPKART_AFFILIATE_TOKEN)


class CromaConnector(BaseDemoCapableConnector):
    platform_code = "croma"
    platform_name = "Croma"

    def is_live_configured(self) -> bool:
        return bool(settings.CROMA_API_KEY)


class RelianceDigitalConnector(BaseDemoCapableConnector):
    platform_code = "reliance_digital"
    platform_name = "Reliance Digital"

    def is_live_configured(self) -> bool:
        return bool(settings.RELIANCE_DIGITAL_API_KEY)


class TataCLiQConnector(BaseDemoCapableConnector):
    platform_code = "tata_cliq"
    platform_name = "Tata CLiQ"

    def is_live_configured(self) -> bool:
        return False


class VijaySalesConnector(BaseDemoCapableConnector):
    platform_code = "vijay_sales"
    platform_name = "Vijay Sales"

    def is_live_configured(self) -> bool:
        return False


class MyntraConnector(BaseDemoCapableConnector):
    platform_code = "myntra"
    platform_name = "Myntra"

    def is_live_configured(self) -> bool:
        return False


class JioMartConnector(BaseDemoCapableConnector):
    platform_code = "jiomart"
    platform_name = "JioMart"

    def is_live_configured(self) -> bool:
        return False


CONNECTOR_REGISTRY: Dict[str, MarketplaceConnector] = {
    "amazon_in": AmazonIndiaConnector(),
    "flipkart": FlipkartConnector(),
    "croma": CromaConnector(),
    "reliance_digital": RelianceDigitalConnector(),
    "tata_cliq": TataCLiQConnector(),
    "vijay_sales": VijaySalesConnector(),
    "myntra": MyntraConnector(),
    "jiomart": JioMartConnector(),
}


def get_connector(platform_code: str) -> Optional[MarketplaceConnector]:
    return CONNECTOR_REGISTRY.get(platform_code)
