import base64
import secrets
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.orm import Session, joinedload

from app.ai.product_search import ProductSearchService
from app.core.config import get_settings
from app.models.models import Product, ProductIdentifier, ProductImage, ProductListing, ProductVariant, ScanResult, ScanSession

settings = get_settings()

ALLOWED_IMAGE_PREFIXES = ("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")


class VisionScanService:
    """Multi-stage product identification pipeline:
    1) Barcode / QR / GTIN / EAN / ASIN lookup (highest precision)
    2) Printed text / OCR catalog match
    3) Configurable Vision model recognition (single frame only, privacy-first)
    4) Catalog similarity / hint match
    Never fabricates prices for unrecognized products and does not store images unless explicitly opted in.
    """

    def __init__(self):
        self.search_svc = ProductSearchService()

    def validate_image_payload(self, image_b64: Optional[str]) -> None:
        if not image_b64:
            return
        if len(image_b64) > 4_200_000:
            raise ValueError("Image exceeds 3 MB upload limit.")
        if image_b64.startswith("data:") and not image_b64.startswith(ALLOWED_IMAGE_PREFIXES):
            raise ValueError("Unsupported image format. Only JPEG, PNG, and WEBP are allowed.")
        raw = image_b64.split(",", 1)[1] if "," in image_b64 else image_b64
        try:
            decoded = base64.b64decode(raw, validate=True)
            if len(decoded) < 16:
                raise ValueError("Image payload appears empty or corrupted.")
        except Exception as exc:
            raise ValueError("Invalid base64 image payload.") from exc

    def _product_card(self, p: Product, confidence: float, method: str, hint: Optional[str] = None) -> Dict[str, Any]:
        listings = [l for v in p.variants for l in v.listings]
        best = min(listings, key=lambda l: l.current_price) if listings else None
        variants = [{"id": v.id, "name": v.variant_name, "mrp": v.verified_mrp} for v in p.variants]
        mode = best.data_source_mode if best else "demo"
        dstatus = {"live": "LIVE VERIFIED", "partner": "PARTNER DATA", "manual": "MANUALLY VERIFIED"}.get(mode, "DEMO DATA")
        return {
            "product_id": p.id,
            "name": p.name,
            "brand": p.brand.name if p.brand else "",
            "category": p.category.name if p.category else "",
            "model_number": p.model_number,
            "image_url": p.image_url,
            "lowest_price": best.current_price if best else None,
            "best_platform": best.platform.name if best and best.platform else None,
            "data_status": dstatus if best else "NO VERIFIED PRICE",
            "confidence": round(confidence, 2),
            "method_used": method,
            "variants": variants,
            "variant_disambiguation_required": len(variants) > 1,
            "note": hint,
        }

    def _vision_model_recognize(self, image_b64: str) -> Optional[str]:
        api_key = settings.VISION_API_KEY or settings.GEMINI_API_KEY
        if not api_key:
            return None
        try:
            mime = "image/jpeg"
            b64_data = image_b64
            if image_b64.startswith("data:") and "," in image_b64:
                header, b64_data = image_b64.split(",", 1)
                mime = header.split(";")[0].replace("data:", "")
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}",
                json={
                    "contents": [
                        {
                            "parts": [
                                {
                                    "text": (
                                        "Identify the retail consumer product shown in this image (brand + model + category, e.g. 'Apple MacBook Air M3' or 'Sony WH-1000XM5'). "
                                        "Ignore any human faces and do NOT attempt facial identification. Do NOT invent any price. Respond with just 2 to 6 keywords."
                                    )
                                },
                                {"inline_data": {"mime_type": mime, "data": b64_data}},
                            ]
                        }
                    ]
                },
                timeout=6.0,
            )
            if resp.status_code == 200:
                return resp.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
        except Exception:
            return None
        return None

    def identify(
        self,
        db: Session,
        barcode: Optional[str] = None,
        ocr_text: Optional[str] = None,
        image_base64: Optional[str] = None,
        filename_hint: Optional[str] = None,
        save_scan_opt_in: bool = False,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        self.validate_image_payload(image_base64)

        candidates: List[Dict[str, Any]] = []
        method_used = "unrecognized"

        # Stage 1: Exact Barcode / QR / GTIN / EAN / ASIN match
        if barcode and barcode.strip():
            code = barcode.strip()
            ident = (
                db.query(ProductIdentifier)
                .filter(
                    (ProductIdentifier.gtin == code)
                    | (ProductIdentifier.ean == code)
                    | (ProductIdentifier.upc == code)
                    | (ProductIdentifier.asin == code)
                    | (ProductIdentifier.model_number.ilike(f"%{code}%"))
                )
                .first()
            )
            prod = None
            if ident:
                prod = (
                    db.query(Product)
                    .options(joinedload(Product.brand), joinedload(Product.category), joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform))
                    .filter(Product.id == ident.product_id, Product.is_deleted == False)
                    .first()
                )
            else:
                prod = (
                    db.query(Product)
                    .options(joinedload(Product.brand), joinedload(Product.category), joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform))
                    .filter((Product.gtin == code) | (Product.model_number.ilike(f"%{code}%")))
                    .first()
                )
            if prod:
                method_used = "barcode"
                candidates.append(self._product_card(prod, 0.99, "barcode", f"Exact GTIN/Barcode match for '{code}'."))

        # Stage 2: OCR label text or Stage 3: Vision Provider + Image Tag Similarity
        search_text = (ocr_text or "").strip()
        if not candidates and image_base64:
            vision_keywords = self._vision_model_recognize(image_base64)
            if vision_keywords:
                method_used = "vision_api"
                search_text = f"{search_text} {vision_keywords}".strip()
        if not candidates and not search_text and filename_hint:
            # Remove file extension and delimiters cleanly
            clean_hint = filename_hint.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
            if len(clean_hint.strip()) >= 3:
                search_text = clean_hint.strip()
                method_used = "image_metadata_hint"

        if not candidates and search_text:
            res, _ = self.search_svc.search(db, query=search_text, limit=3)
            for idx, r in enumerate(res):
                prod = (
                    db.query(Product)
                    .options(joinedload(Product.brand), joinedload(Product.category), joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform))
                    .filter(Product.id == r["id"])
                    .first()
                )
                if prod:
                    rel = r.get("relevance_score", 0.4)
                    conf = max(0.38, min(0.92, 0.50 + rel * 0.4 - idx * 0.08))
                    m_label = method_used if method_used != "unrecognized" else "ocr"
                    candidates.append(self._product_card(prod, conf, m_label, f"Matched via label/visual tokens: '{search_text[:60]}'"))
            if candidates and method_used == "unrecognized":
                method_used = "ocr"

        # Log privacy-preserving scan session (image is NEVER stored unless explicit opt-in)
        sess_tok = secrets.token_hex(12)
        sess = ScanSession(
            user_id=user_id,
            session_token=sess_tok,
            input_mode="barcode" if barcode else ("ocr" if ocr_text else "camera_frame"),
            detected_barcode=barcode[:64] if barcode else None,
            ocr_text=search_text[:500] if (search_text and save_scan_opt_in) else None,
            save_scan_opt_in=save_scan_opt_in,
            image_stored=bool(save_scan_opt_in and image_base64),
            image_preview_b64=image_base64[:120000] if (save_scan_opt_in and image_base64) else None,
        )
        db.add(sess)
        db.flush()
        for c in candidates:
            db.add(
                ScanResult(
                    scan_session_id=sess.id,
                    product_id=c["product_id"],
                    candidate_label=c["name"],
                    confidence=c["confidence"],
                    method_used=c["method_used"],
                    confirmed_by_user=(c["confidence"] >= 0.95),
                )
            )
        db.commit()

        top = candidates[0] if candidates else None
        needs_confirmation = bool(top and top["confidence"] < 0.85)
        confirmation_prompt = (
            f"This looks like {top['name']} (confidence {int(top['confidence'] * 100)}%). Confirm?"
            if needs_confirmation and top
            else None
        )

        return {
            "session_token": sess_tok,
            "recognized": len(candidates) > 0,
            "method_used": method_used,
            "needs_confirmation": needs_confirmation,
            "confirmation_prompt": confirmation_prompt,
            "image_stored": sess.image_stored,
            "privacy_notice": "Scan processed transiently. Images are not stored unless you opt in to Scan History." if not sess.image_stored else "Saved to your opt-in Scan History.",
            "candidates": candidates,
            "unrecognized_message": (
                None
                if candidates
                else "No matching product found in SmartBuy catalog. Prices cannot be invented for unrecognized items — submit the model details below for admin review or search by text."
            ),
        }
