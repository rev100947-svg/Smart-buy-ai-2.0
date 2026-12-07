from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
import time


@dataclass
class ConnectorResult:
    platform_code: str
    data_source_mode: str  # "live" | "cached" | "demo"
    last_updated_at: datetime
    payload: Dict[str, Any]
    limitation_note: Optional[str] = None


class MarketplaceConnector(ABC):
    """Consistent interface for all authorized marketplace data connectors."""

    platform_code: str
    platform_name: str

    def __init__(self, max_retries: int = 3, base_backoff_sec: float = 0.2):
        self.max_retries = max_retries
        self.base_backoff_sec = base_backoff_sec

    def _with_retry(self, fn: Callable[[], Any]) -> Any:
        last_err = None
        for attempt in range(self.max_retries):
            try:
                return fn()
            except Exception as exc:
                last_err = exc
                time.sleep(self.base_backoff_sec * (2 ** attempt))
        raise RuntimeError(f"Connector {self.platform_code} failed after {self.max_retries} retries: {last_err}")

    @abstractmethod
    def is_live_configured(self) -> bool:
        ...

    @abstractmethod
    def fetch_product(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        ...

    @abstractmethod
    def fetch_price(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        ...

    @abstractmethod
    def fetch_availability(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        ...

    @abstractmethod
    def fetch_offers(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        ...

    @abstractmethod
    def fetch_seller_information(self, external_id: str, db_listing: Any = None) -> ConnectorResult:
        ...

    def health_check(self) -> Dict[str, Any]:
        return {
            "platform_code": self.platform_code,
            "platform_name": self.platform_name,
            "live_credentials_configured": self.is_live_configured(),
            "mode": "live" if self.is_live_configured() else "demo_adapter",
            "status": "healthy",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
