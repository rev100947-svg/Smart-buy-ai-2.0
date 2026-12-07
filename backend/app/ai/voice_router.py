import re
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.models import VoiceCommandLog


class VoiceCommandRouter:
    """Maps spoken commands (English / Hindi / Telugu / Tamil transliterations) to safe
    structured frontend/API actions. Mutating actions always require user confirmation."""

    LANG_SWITCH_MAP = {
        "hindi": "hi", "हिंदी": "hi",
        "telugu": "te", "తెలుగు": "te",
        "tamil": "ta", "தமிழ்": "ta",
        "kannada": "kn", "malayalam": "ml", "marathi": "mr",
        "bengali": "bn", "gujarati": "gu", "punjabi": "pa",
        "odia": "or", "urdu": "ur", "english": "en",
    }

    def route(
        self,
        db: Session,
        transcript: str,
        language: str = "en",
        current_product_id: Optional[int] = None,
        save_transcript_opt_in: bool = False,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        raw = (transcript or "").strip()
        q = raw.lower()

        action_type = "search"
        requires_confirmation = False
        params: Dict[str, Any] = {"query": raw}
        spoken_summary = f"Searching SmartBuy catalog for {raw}."

        # 1. Switch language
        if any(w in q for w in ("switch to ", "change language", "bhasha", "language to ")):
            target_lang = None
            for lname, lcode in self.LANG_SWITCH_MAP.items():
                if lname in q:
                    target_lang = lcode
                    break
            if target_lang:
                action_type = "switch_language"
                params = {"language": target_lang}
                spoken_summary = f"Switching interface language to {target_lang.upper()}."

        # 2. Open Camera Scan
        elif any(w in q for w in ("scan this", "open camera", "camera scan", "check object", "barcode")):
            action_type = "open_camera"
            params = {"route": "/scan"}
            spoken_summary = "Opening Live Camera Object Check."

        # 3. Open Customer Care
        elif any(w in q for w in ("customer care", "support", "helpline", "complaint", "warranty check")):
            action_type = "open_support"
            params = {"route": "/support"}
            spoken_summary = "Opening Verified Customer Care and Support Directory."

        # 4. Read Summary Aloud
        elif any(w in q for w in ("read the summary", "read aloud", "speak summary", "bol ke sunao")):
            action_type = "read_aloud"
            params = {}
            spoken_summary = "Reading summary aloud."

        # 5. Add to Wishlist (Requires confirmation!)
        elif any(w in q for w in ("wishlist", "watchlist", "save this product", "save item")):
            action_type = "wishlist_add"
            requires_confirmation = True
            params = {"product_id": current_product_id}
            spoken_summary = "Confirm adding this product to your watchlist."

        # 6. Set Price Alert (Requires confirmation!)
        elif "alert" in q or "notify me" in q:
            action_type = "price_alert"
            requires_confirmation = True
            amt_m = re.search(r"[₹rs.\s]*([\d,]+)\s*(k)?", q)
            target_p = None
            if amt_m:
                target_p = float(amt_m.group(1).replace(",", "")) * (1000 if amt_m.group(2) else 1)
            params = {"product_id": current_product_id, "target_price": target_p}
            spoken_summary = (
                f"Confirm setting price alert at ₹{target_p:,.0f}." if target_p else "Confirm target price for alert."
            )

        # 7. Buy or Wait
        elif any(w in q for w in ("buy this now", "buy or wait", "should i wait", "right time")):
            action_type = "buy_wait"
            params = {"product_id": current_product_id}
            spoken_summary = "Checking Buy Now or Wait verdict from historical price patterns."

        # 8. Lowest Price
        elif any(w in q for w in ("lowest price", "cheapest price", "best price", "kitne ka hai")):
            action_type = "lowest_price"
            params = {"product_id": current_product_id}
            spoken_summary = "Checking lowest verified platform price."

        # 9. Show Reviews / Videos
        elif "video" in q or "youtube" in q:
            action_type = "show_videos"
            params = {"tab": "videos", "product_id": current_product_id}
            spoken_summary = "Switching to Video Reviews tab."
        elif "review" in q:
            action_type = "show_reviews"
            params = {"tab": "reviews", "product_id": current_product_id}
            spoken_summary = "Switching to Unified Reviews Hub."

        # 10. Compare
        elif "compare" in q:
            action_type = "compare"
            params = {"route": "/compare"}
            spoken_summary = "Opening side-by-side Product Comparison."

        # 11. Filter application
        elif any(w in q for w in ("show only", "filter", "5g", "8gb ram", "16gb ram")):
            action_type = "filter"
            extracted: Dict[str, Any] = {}
            if "5g" in q:
                extracted["network"] = "5G"
            ram_m = re.search(r"\b(6|8|12|16)\s*gb\b", q)
            if ram_m:
                extracted["ram_gb"] = f"{ram_m.group(1)}GB"
            if "phone" in q:
                extracted["category"] = "smartphones"
            elif "laptop" in q:
                extracted["category"] = "laptops"
            params = {"filters": extracted, "query": raw}
            spoken_summary = "Applying requested filters to product catalog."

        # Log command type ONLY; transcript only stored when explicit opt-in consent given
        db.add(
            VoiceCommandLog(
                user_id=user_id,
                command_type=action_type,
                language=language,
                transcript=raw if save_transcript_opt_in else None,
            )
        )
        db.commit()

        return {
            "action_type": action_type,
            "requires_confirmation": requires_confirmation,
            "editable_transcript": raw,
            "params": params,
            "spoken_summary": spoken_summary,
            "transcript_stored": save_transcript_opt_in,
        }
