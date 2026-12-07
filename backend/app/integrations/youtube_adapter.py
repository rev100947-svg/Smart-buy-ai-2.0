from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.orm import Session

from app.core.cache import cache
from app.core.config import get_settings
from app.models.models import BlockedChannel, Product, ProductVideo

settings = get_settings()

SPONSORED_KEYWORDS = ("#ad", "sponsored", "paid promotion", "collab", "in partnership with")


class YouTubeAdapter:
    """Official YouTube Data API v3 integration with caching, quota fallback, and creator attribution."""

    def is_configured(self) -> bool:
        return bool(settings.YOUTUBE_API_KEY)

    def fetch_product_videos(
        self,
        db: Session,
        product: Product,
        tab: Optional[str] = None,
        language: str = "en",
    ) -> Dict[str, Any]:
        blocked = {b.channel_name.lower() for b in db.query(BlockedChannel).all()}
        cache_key = f"yt_videos:{product.id}:{tab or 'all'}:{language}"
        cached = cache.get(cache_key)
        if cached:
            return {**cached, "cached": True}

        db_rows = (
            db.query(ProductVideo)
            .filter(ProductVideo.product_id == product.id, ProductVideo.is_hidden == False)
            .order_by(ProductVideo.is_pinned.desc(), ProductVideo.view_count.desc(), ProductVideo.id.asc())
            .all()
        )

        # Optionally query YouTube Data API v3 if key is configured on backend
        live_items: List[Dict[str, Any]] = []
        api_status = "demo_fallback"
        api_message = "YOUTUBE_API_KEY not configured on server; serving curated catalog video links (DEMO DATA)."

        if settings.YOUTUBE_API_KEY:
            model_short = product.name.split("(")[0].strip()
            lang_hint = {"hi": "hindi", "te": "telugu", "ta": "tamil"}.get(language, "")
            suffix = {
                "expert_review": "review",
                "unboxing": "unboxing",
                "comparison": "comparison",
                "long_term": "long term review",
                "buying_guide": "buying guide",
                "regional": f"{lang_hint} review".strip(),
            }.get(tab or "expert_review", "review")
            query = f"{model_short} {suffix}".strip()
            try:
                resp = httpx.get(
                    "https://www.googleapis.com/youtube/v3/search",
                    params={
                        "part": "snippet",
                        "q": query,
                        "type": "video",
                        "maxResults": 6,
                        "key": settings.YOUTUBE_API_KEY,
                    },
                    timeout=5.0,
                )
                if resp.status_code == 200:
                    api_status = "live_youtube_api"
                    api_message = "Fetched via Official YouTube Data API v3."
                    for item in resp.json().get("items", []):
                        snip = item.get("snippet", {})
                        vid = item.get("id", {}).get("videoId")
                        ch = snip.get("channelTitle", "YouTube Creator")
                        if not vid or ch.lower() in blocked:
                            continue
                        desc_low = f"{snip.get('title', '')} {snip.get('description', '')}".lower()
                        is_sp = any(k in desc_low for k in SPONSORED_KEYWORDS)
                        live_items.append(
                            {
                                "id": f"yt_{vid}",
                                "product_id": product.id,
                                "title": snip.get("title"),
                                "creator": ch,
                                "source": "YouTube Data API v3",
                                "video_type": tab or "expert_review",
                                "video_url": f"https://www.youtube.com/watch?v={vid}",
                                "embed_url": f"https://www.youtube.com/embed/{vid}",
                                "youtube_video_id": vid,
                                "thumbnail_url": snip.get("thumbnails", {}).get("medium", {}).get("url"),
                                "published_at": (snip.get("publishedAt") or "")[:10],
                                "duration": "YouTube",
                                "view_count": None,
                                "language": language,
                                "is_pinned": False,
                                "is_sponsored": is_sp,
                                "data_status": "LIVE VERIFIED",
                            }
                        )
                elif resp.status_code in (403, 429):
                    api_status = "quota_exceeded"
                    api_message = "YouTube API quota limit reached; displaying cached/curated catalog links safely."
                else:
                    api_status = "upstream_error"
                    api_message = f"YouTube API returned HTTP {resp.status_code}; showing fallback video records."
            except Exception:
                api_status = "network_error"
                api_message = "Could not reach YouTube Data API; showing curated catalog fallback."

        fallback_items: List[Dict[str, Any]] = []
        for v in db_rows:
            if v.creator.lower() in blocked:
                continue
            if tab and tab != "regional" and v.video_type != tab:
                continue
            if tab == "regional" and v.language == "en":
                continue
            fallback_items.append(
                {
                    "id": v.id,
                    "product_id": v.product_id,
                    "title": v.title,
                    "creator": v.creator,
                    "source": v.source,
                    "video_type": v.video_type,
                    "video_url": v.video_url,
                    "embed_url": f"https://www.youtube.com/embed/{v.youtube_video_id}" if v.youtube_video_id else None,
                    "youtube_video_id": v.youtube_video_id,
                    "thumbnail_url": v.thumbnail_url,
                    "published_at": v.published_at,
                    "duration": v.duration,
                    "view_count": v.view_count,
                    "language": v.language,
                    "is_pinned": v.is_pinned,
                    "is_sponsored": v.is_sponsored,
                    "ai_summary": v.ai_summary,
                    "transcript_source_url": v.transcript_source_url,
                    "data_status": "DEMO DATA" if not v.youtube_video_id else "MANUALLY VERIFIED",
                }
            )

        combined = live_items + fallback_items
        payload = {
            "product_id": product.id,
            "api_status": api_status,
            "api_message": api_message,
            "cached_at": datetime.now(timezone.utc).isoformat(),
            "videos": combined,
            "cached": False,
        }
        cache.set(cache_key, payload, ttl_seconds=300)
        return payload
