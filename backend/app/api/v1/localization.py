from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.translations_catalog import BACKEND_UI_TRANSLATIONS, SUPPORTED_LANGUAGES, translate_content
from app.middleware.auth import ai_rate_limiter, get_current_user, get_optional_user
from app.models.models import (
    AIConversation,
    ConsentRecord,
    LanguageConfig,
    PriceAlert,
    PurchaseRecord,
    SavedSearch,
    ScanSession,
    SearchHistory,
    User,
    VoiceCommandLog,
    Wishlist,
)

router = APIRouter(tags=["Localization & Privacy"])


@router.get("/languages")
def list_languages(db: Session = Depends(get_db)):
    rows = db.query(LanguageConfig).filter(LanguageConfig.is_active == True).order_by(LanguageConfig.id).all()
    if not rows:
        return {"languages": SUPPORTED_LANGUAGES}
    return {
        "languages": [
            {
                "code": r.code,
                "name": r.name,
                "native_name": r.native_name,
                "is_rtl": r.is_rtl,
                "coverage_pct": r.coverage_pct,
            }
            for r in rows
        ]
    }


@router.get("/translations/{lang}")
def get_ui_translations(lang: str, db: Session = Depends(get_db)):
    code = lang.lower()
    lang_row = db.query(LanguageConfig).filter(LanguageConfig.code == code).first()
    meta = (
        {"code": lang_row.code, "name": lang_row.name, "native_name": lang_row.native_name, "is_rtl": lang_row.is_rtl}
        if lang_row
        else next((l for l in SUPPORTED_LANGUAGES if l["code"] == code), SUPPORTED_LANGUAGES[0])
    )
    strings = BACKEND_UI_TRANSLATIONS.get(code, BACKEND_UI_TRANSLATIONS["en"])
    return {"language": meta, "strings": strings}


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)
    target_language: str = Field(..., pattern="^(en|hi|te|ta|kn|ml|mr|bn|gu|pa|or|ur)$")
    entity_type: str = "text"
    entity_id: str = "ad_hoc"
    field_name: str = "body"


@router.post("/translate")
def translate_dynamic_text(
    payload: TranslateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    ai_rate_limiter.check(f"tr:{client_ip}")
    return translate_content(
        db=db,
        text=payload.text,
        target_language=payload.target_language,
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        field_name=payload.field_name,
    )


class ConsentUpdateRequest(BaseModel):
    consent_type: str = Field(..., pattern="^(camera|microphone|location|scan_history|voice_history|cookies|dpdp|personalization)$")
    granted: bool
    session_key: Optional[str] = None


@router.get("/privacy/consents")
def get_privacy_consents(user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    if not user:
        return {
            "authenticated": False,
            "defaults": {"camera": False, "microphone": False, "location": False, "scan_history": False, "voice_history": False, "personalization": False},
            "dpdp_notice": "Camera images and voice audio are NOT stored by default. Storage requires explicit opt-in consent.",
        }
    prof = user.profile
    records = db.query(ConsentRecord).filter(ConsentRecord.user_id == user.id).order_by(ConsentRecord.created_at.desc()).limit(25).all()
    return {
        "authenticated": True,
        "consents": {
            "camera": prof.consent_camera if prof else False,
            "microphone": prof.consent_voice if prof else False,
            "location": prof.consent_location if prof else False,
            "personalization": prof.consent_personalization if prof else True,
        },
        "history": [
            {"id": r.id, "consent_type": r.consent_type, "granted": r.granted, "policy_version": r.policy_version, "created_at": r.created_at.isoformat()}
            for r in records
        ],
    }


@router.post("/privacy/consents")
def record_privacy_consent(
    payload: ConsentUpdateRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rec = ConsentRecord(
        user_id=user.id if user else None,
        session_key=payload.session_key,
        consent_type=payload.consent_type,
        granted=payload.granted,
        policy_version="2.0",
    )
    db.add(rec)
    if user and user.profile:
        if payload.consent_type == "camera":
            user.profile.consent_camera = payload.granted
        elif payload.consent_type == "microphone":
            user.profile.consent_voice = payload.granted
        elif payload.consent_type == "location":
            user.profile.consent_location = payload.granted
        elif payload.consent_type == "personalization":
            user.profile.consent_personalization = payload.granted
    db.commit()
    return {"status": "recorded", "consent_type": payload.consent_type, "granted": payload.granted}


@router.get("/privacy/export")
def export_user_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wishlists = db.query(Wishlist).filter(Wishlist.user_id == user.id).all()
    alerts = db.query(PriceAlert).filter(PriceAlert.user_id == user.id).all()
    purchases = db.query(PurchaseRecord).filter(PurchaseRecord.user_id == user.id).all()
    saved_searches = db.query(SavedSearch).filter(SavedSearch.user_id == user.id).all()
    consents = db.query(ConsentRecord).filter(ConsentRecord.user_id == user.id).all()
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name, "language": user.preferred_language},
        "wishlists_count": len(wishlists),
        "alerts": [{"id": a.id, "product_id": a.product_id, "target_price": a.target_price} for a in alerts],
        "purchases": [{"id": p.id, "product_id": p.product_id, "purchase_price": p.purchase_price} for p in purchases],
        "saved_searches": [{"id": s.id, "name": s.name, "query": s.query_text} for s in saved_searches],
        "consents": [{"type": c.consent_type, "granted": c.granted, "at": c.created_at.isoformat()} for c in consents],
    }


@router.delete("/privacy/account-data")
def delete_optional_activity_data(scope: str = "activity", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    deleted_counts: Dict[str, int] = {}
    deleted_counts["scans"] = db.query(ScanSession).filter(ScanSession.user_id == user.id).delete()
    deleted_counts["voice_logs"] = db.query(VoiceCommandLog).filter(VoiceCommandLog.user_id == user.id).delete()
    deleted_counts["search_history"] = db.query(SearchHistory).filter(SearchHistory.user_id == user.id).delete()
    deleted_counts["ai_conversations"] = db.query(AIConversation).filter(AIConversation.user_id == user.id).delete()
    if scope == "deactivate":
        user.is_active = False
        user.is_deleted = True
    db.commit()
    return {"status": "deleted", "scope": scope, "deleted_counts": deleted_counts}
